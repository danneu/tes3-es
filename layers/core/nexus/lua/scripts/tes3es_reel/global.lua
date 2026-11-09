-- Does for player.lua what only a global script may: pause and resume the
-- world, move the player and the shot's NPCs into place, set the NPCs'
-- local script variables, and make them talk.
local core = require('openmw.core')
local util = require('openmw.util')
local world = require('openmw.world')

local CELL_SIZE = 8192

local function moveTo(object, p, yaw)
    local pos = util.vector3(p[1], p[2], p[3])
    local cell = world.getExteriorCell(math.floor(pos.x / CELL_SIZE), math.floor(pos.y / CELL_SIZE))
    local options = { onGround = true }
    if yaw then options.rotation = util.transform.rotateZ(yaw) end
    object:teleport(cell, pos, options)
end

return {
    eventHandlers = {
        TES3ES_ReelHold = function() world.pause('tes3es_reel') end,
        TES3ES_ReelGo = function() world.unpause('tes3es_reel') end,
        TES3ES_ReelPlace = function(e) moveTo(e.player, e.position, e.yaw) end,
        TES3ES_ReelPrepare = function(e)
            local spec = e.spec
            if spec.position then moveTo(e.actor, spec.position, spec.yaw) end
            local script = world.mwscript.getLocalScript(e.actor)
            for name, value in pairs(spec.script or {}) do
                script.variables[name] = value
            end
            core.sound.stopSay(e.actor)
            e.actor:addScript('scripts/tes3es_reel/actor.lua')
            if spec.travel then e.actor:sendEvent('TES3ES_ReelTravel', { to = spec.travel }) end
        end,
        TES3ES_ReelSay = function(e)
            core.sound.say(e.file, e.actor, e.text)
        end,
    },
}
