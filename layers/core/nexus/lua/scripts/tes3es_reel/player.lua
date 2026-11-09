-- Plays the reel shot reel.py wrote to scene.lua: its steps, in order
-- (reel.toml says what each does). Prints the markers reel.py cuts the
-- recording by: TES3ES_REEL_START when the shot starts, TES3ES_REEL_END
-- when its last step ends. The game loads faster than the recorder
-- starts, so the world stays paused for HOLD seconds from the first
-- frame; the player and the shot's NPCs are put in place inside it.
local camera = require('openmw.camera')
local core = require('openmw.core')
local nearby = require('openmw.nearby')
local self = require('openmw.self')
local util = require('openmw.util')
local vfs = require('openmw.vfs')
local I = require('openmw.interfaces')
local scene = require('scripts.tes3es_reel.scene')

local HOLD = 3      -- seconds; the recorder starts well inside it
local ARRIVE = 40   -- units from a walk point that count as reaching it
local TURN = 1.5    -- radians a second the player turns at most while walking
local NECK = 1.75   -- radians a glance turns the head at most

local held, start, last, prepared, done
local actors = {}   -- record id -> the NPC
local speakers = {} -- the NPCs told to say a line, so later lines wait for them
local index, began, state = 0, nil, nil  -- the step running, when it began, its own data

local function findActor(id)
    for _, actor in ipairs(nearby.actors) do
        if actor.recordId == id:lower() then return actor end
    end
end

-- Eased 0..1 over [after, after + seconds].
local function ease(t, after, seconds)
    local x = math.min(math.max((t - after) / seconds, 0), 1)
    return x * x * (3 - 2 * x)
end

-- An angle as the shortest turn, in [-pi, pi).
local function wrap(a)
    return (a + math.pi) % (2 * math.pi) - math.pi
end

local function yawTo(pos)
    local d = pos - self.position
    return math.atan2(d.x, d.y)
end

-- The head turned from the body toward the glance's actor: eased in over
-- `turn` seconds from `after`, following them for `hold` seconds, and
-- eased back to the body's heading over `back` seconds; with `amount`,
-- only that share of the way toward them. The built-in
-- camera script zeroes the extra yaw in onUpdate, before this runs in
-- onFrame.
local function glance(t)
    local g = scene.glance
    local w = ease(t, g.after, g.turn) * (1 - ease(t, g.after + g.turn + g.hold, g.back))
    if w == 0 then return 0 end
    local turn = wrap(yawTo(actors[g.at].position) - self.rotation:getYaw()) * (g.amount or 1)
    return w * math.min(math.max(turn, -NECK), NECK)
end

local function finish(marker)
    self.controls.movement = 0
    self.controls.yawChange = 0
    camera.setExtraYaw(0)
    print(marker)
    done = true
end

-- Each step kind: called every frame with the seconds since the step
-- began and since the last frame; returns true once the step is over.
local run = {}

function run.wait(step, t)
    return t >= step.wait
end

function run.face(step, t)
    state = state or { from = self.rotation:getYaw(), to = yawTo(actors[step.face].position) }
    local want = state.from + wrap(state.to - state.from) * ease(t, 0, step.seconds)
    self.controls.yawChange = wrap(want - self.rotation:getYaw())
    return t >= step.seconds
end

-- Whether the step after this one keeps the player walking: another walk,
-- or a line said along the way (async), so the walk doesn't stop between.
local function walkGoesOn()
    local after = scene.steps[index + 1]
    return after and (after.walk or (after.say and after.async))
end

function run.walk(step, _, dt)
    state = state or { point = 1 }
    local p = step.walk[state.point]
    local target = util.vector3(p[1], p[2], self.position.z)
    if (target - self.position):length() < ARRIVE then
        state.point = state.point + 1
        if state.point > #step.walk then
            if not walkGoesOn() then self.controls.movement = 0 end
            self.controls.yawChange = 0
            return true
        end
        return false
    end
    local turn = wrap(yawTo(target) - self.rotation:getYaw())
    self.controls.yawChange = math.min(math.max(turn, -TURN * dt), TURN * dt)
    self.controls.movement = 1
    return false
end

local function anyoneTalking()
    for _, actor in ipairs(speakers) do
        if core.sound.isSayActive(actor) then return true end
    end
    return false
end

function run.say(step)
    local actor = actors[step.by]
    if not state then
        if anyoneTalking() then return false end
        core.sendGlobalEvent('TES3ES_ReelSay', { actor = actor, file = step.say.file, text = step.say.text })
        table.insert(speakers, actor)
        state = {}
        if step.async then return true end
    end
    if core.sound.isSayActive(actor) then
        state.spoke = true
    end
    return state.spoke and not core.sound.isSayActive(actor)
end

-- The player eases to a stop and keeps turning to the actor until no one
-- is talking; a line said just before (async) may not be playing yet on
-- the first frames, so the step lasts at least STOP seconds.
local STOP = 0.5    -- seconds the player takes to stop

function run.track(step, t, dt)
    self.controls.movement = math.max(0, 1 - t / STOP)
    local turn = wrap(yawTo(actors[step.track].position) - self.rotation:getYaw())
    self.controls.yawChange = math.min(math.max(turn, -TURN * dt), TURN * dt)
    return t >= STOP and not anyoneTalking()
end

local function kind(step)
    for name in pairs(run) do
        if step[name] then return name end
    end
end

-- Records name voice files .wav; the game ships .mp3.
local function checkFiles()
    for _, step in ipairs(scene.steps) do
        if step.say and not vfs.fileExists(step.say.file) then
            local mp3 = step.say.file:gsub('%.wav$', '.mp3')
            if not vfs.fileExists(mp3) then return 'no file ' .. step.say.file end
            step.say.file = mp3
        end
    end
end

-- Find every NPC of the shot and put it in place; true once all are.
local function prepare()
    for _, spec in ipairs(scene.actors or {}) do
        actors[spec.id] = actors[spec.id] or findActor(spec.id)
        if not actors[spec.id] then return false end
    end
    for _, spec in ipairs(scene.actors or {}) do
        core.sendGlobalEvent('TES3ES_ReelPrepare', { actor = actors[spec.id], spec = spec })
    end
    return true
end

return {
    engineHandlers = {
        onFrame = function()
            if done then return end
            local now = core.getRealTime()
            local dt = now - (last or now)
            last = now
            local look = scene.look
            if not held then
                held = now
                core.sendGlobalEvent('TES3ES_ReelHold')
                local missing = checkFiles()
                if missing then return finish('TES3ES_REEL_FAIL ' .. missing) end
            end
            -- The player moves only once the NPCs' scripts are set: one
            -- that talks when the player comes near would otherwise talk
            -- first, and stopping it leaves its subtitle up.
            if not prepared and prepare() then
                prepared = true
                if scene.position then
                    core.sendGlobalEvent('TES3ES_ReelPlace',
                        { player = self.object, position = scene.position, yaw = scene.yaw })
                end
            end
            if not start then
                -- The camera takes the shot's first pitch during the hold,
                -- so it doesn't jump there when the shot starts.
                if look then camera.setPitch(look.from) end
                if now - held < HOLD then return end
                if not prepared then return finish('TES3ES_REEL_FAIL an actor of the shot is not nearby') end
                -- The steps move the player; input doesn't.
                I.Controls.overrideMovementControls(true)
                self.controls.run = false
                start = now
                core.sendGlobalEvent('TES3ES_ReelGo')
                print('TES3ES_REEL_START')
            end
            if look then
                camera.setPitch(look.from + (look.to - look.from) * ease(now - start, look.after, look.seconds))
            end
            if scene.glance then camera.setExtraYaw(glance(now - start)) end
            if index == 0 or run[kind(scene.steps[index])](scene.steps[index], now - began, dt) then
                index, began, state = index + 1, now, nil
                if index > #scene.steps then return finish('TES3ES_REEL_END') end
            end
            if now - start > (scene.limit or 60) then
                finish('TES3ES_REEL_FAIL step ' .. index .. ' did not end')
            end
        end,
    },
}
