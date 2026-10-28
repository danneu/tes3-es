-- Does for player.lua what only a global script may: pause and resume the
-- world, set the speaker's local script variables, and make them talk.
local core = require('openmw.core')
local world = require('openmw.world')

return {
    eventHandlers = {
        TES3ES_ReelHold = function() world.pause('tes3es_reel') end,
        TES3ES_ReelGo = function() world.unpause('tes3es_reel') end,
        TES3ES_ReelPrepare = function(e)
            local script = world.mwscript.getLocalScript(e.actor)
            for name, value in pairs(e.variables or {}) do
                script.variables[name] = value
            end
            core.sound.stopSay(e.actor)
        end,
        TES3ES_ReelSay = function(e)
            core.sound.say(e.file, e.actor, e.text)
        end,
    },
}
