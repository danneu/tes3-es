-- Plays the reel shot reel.py wrote to scene.lua and prints the markers it
-- cuts the recording by: TES3ES_REEL_START when the shot starts,
-- TES3ES_REEL_END `tail` seconds after the speaker stops talking. The game
-- loads faster than the recorder starts, so the world stays paused for
-- HOLD seconds from the first frame before the shot starts; the speaker is
-- prepared inside it.
local camera = require('openmw.camera')
local core = require('openmw.core')
local nearby = require('openmw.nearby')
local vfs = require('openmw.vfs')
local scene = require('scripts.tes3es_reel.scene')

local HOLD = 3  -- seconds; the recorder starts well inside it

local held, start, speaker, prepared, said, spoke, quiet, done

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

local function finish(marker)
    print(marker)
    done = true
end

return {
    engineHandlers = {
        onFrame = function()
            if done then return end
            local now = core.getRealTime()
            local look = scene.look
            if not held then
                held = now
                core.sendGlobalEvent('TES3ES_ReelHold')
                if scene.line and not vfs.fileExists(scene.line.file) then
                    -- Records name voice files .wav; the game ships .mp3.
                    local mp3 = scene.line.file:gsub('%.wav$', '.mp3')
                    if not vfs.fileExists(mp3) then
                        return finish('TES3ES_REEL_FAIL no file ' .. scene.line.file)
                    end
                    scene.line.file = mp3
                end
            end
            speaker = speaker or findActor(scene.speaker)
            if speaker and not prepared then
                core.sendGlobalEvent('TES3ES_ReelPrepare', { actor = speaker, variables = scene.script })
                prepared = true
            end
            if not start then
                -- The camera takes the shot's first pitch during the hold,
                -- so it doesn't jump there when the shot starts.
                if look then camera.setPitch(look.from) end
                if now - held < HOLD then return end
                if not prepared then return finish('TES3ES_REEL_FAIL no speaker ' .. scene.speaker) end
                start = now
                core.sendGlobalEvent('TES3ES_ReelGo')
                print('TES3ES_REEL_START')
            end
            local t = now - start
            if look then
                camera.setPitch(look.from + (look.to - look.from) * ease(t, look.after, look.seconds))
            end
            if scene.line and not said and t >= (scene.lead or 0) then
                core.sendGlobalEvent('TES3ES_ReelSay', {
                    actor = speaker, file = scene.line.file, text = scene.line.text })
                said = true
            end
            if core.sound.isSayActive(speaker) then
                spoke = true
            elseif spoke then
                quiet = quiet or now
                if now - quiet >= (scene.tail or 0) then return finish('TES3ES_REEL_END') end
            end
            if t > (scene.limit or 15) then
                finish('TES3ES_REEL_FAIL no line ended')
            end
        end,
    },
}
