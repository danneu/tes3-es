-- Sets up the screenshot scene shoot.py wrote to scene.lua, then prints a
-- marker the driver waits for.
local core = require('openmw.core')
local camera = require('openmw.camera')
local nearby = require('openmw.nearby')
local self = require('openmw.self')
local types = require('openmw.types')
local I = require('openmw.interfaces')
local scene = require('scripts.tes3es_shots.scene')

local SETTLE = 5   -- seconds after load before moving the player
local PLACE = 0.3  -- seconds after moving before opening the UI; an NPC walks toward the player if given longer
local SHOW = 2     -- seconds after opening before the capture

local start, placed, opened, done

local function findActor(id)
    for _, actor in ipairs(nearby.actors) do
        if actor.recordId == id then return actor end
    end
end

local function fail(why)
    print('TES3ES_SHOT_FAIL ' .. why)
    done = true
end

return {
    engineHandlers = {
        onFrame = function()
            if done then return end
            local now = core.getRealTime()
            start = start or now
            if not placed and now - start >= SETTLE then
                if types.NPC.record(self).isMale == scene.female then
                    return fail('player is not ' .. (scene.female and 'female' or 'male'))
                end
                local actor
                if scene.actor then
                    actor = findActor(scene.actor.id)
                    if not actor then return fail('no actor ' .. scene.actor.id) end
                end
                for _, topic in ipairs(scene.topics or {}) do
                    self.type.addTopic(self, topic)
                end
                core.sendGlobalEvent('TES3ES_Stage', { actor = actor, player = self.object })
                placed = now
            elseif placed and not opened and now - placed >= PLACE then
                camera.setPitch(scene.pitch or 0)
                if scene.mode then
                    local target = scene.actor and findActor(scene.actor.id)
                    if scene.item then
                        target = self.type.inventory(self):find(scene.item)
                        if not target then return fail('no item ' .. scene.item) end
                    end
                    I.UI.addMode(scene.mode, { target = target, windows = scene.windows })
                end
                opened = now
            elseif opened and now - opened >= SHOW then
                print('TES3ES_SHOT_READY')
                done = true
            end
        end,
    },
}
