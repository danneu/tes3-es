-- Moves the player and the scene's NPC into place for the screenshot
-- shoot.py wrote to scene.lua.
local types = require('openmw.types')
local util = require('openmw.util')
local world = require('openmw.world')
local scene = require('scripts.tes3es_shots.scene')

local CELL_SIZE = 8192

local function silenceAround(cell)
    local silence = {}
    for _, id in ipairs(scene.silence or {}) do silence[id] = true end
    if not next(silence) or not cell.isExterior then return end
    for dx = -1, 1 do
        for dy = -1, 1 do
            local c = world.getExteriorCell(cell.gridX + dx, cell.gridY + dy)
            for _, obj in ipairs(c:getAll()) do
                local script = world.mwscript.getLocalScript(obj)
                if script and silence[script.recordId:lower()] then
                    script.variables.done = 1
                end
            end
        end
    end
end

local function yawOf(v) return math.atan2(v.x, v.y) end

return {
    eventHandlers = {
        TES3ES_Stage = function(e)
            local p = scene.position
            local pos = util.vector3(p[1], p[2], p[3])
            local cell = world.getExteriorCell(math.floor(pos.x / CELL_SIZE), math.floor(pos.y / CELL_SIZE))
            silenceAround(cell)
            local yaw = scene.yaw
            e.player:teleport(cell, pos, { rotation = util.transform.rotateZ(yaw), onGround = true })
            for _, entry in ipairs(scene.journal or {}) do
                types.Player.quests(e.player)[entry[1]]:addJournalEntry(entry[2])
            end
            if scene.item then
                world.createObject(scene.item, 1):moveInto(types.Actor.inventory(e.player))
            end
            if e.actor then
                local fwd = util.vector3(math.sin(yaw), math.cos(yaw), 0)
                local right = util.vector3(math.cos(yaw), -math.sin(yaw), 0)
                local at = pos + fwd * scene.actor.ahead - right * scene.actor.left
                e.actor:teleport(cell, at, { rotation = util.transform.rotateZ(yawOf(pos - at)), onGround = true })
                e.actor:addScript('scripts/tes3es_shots/actor.lua')
            end
        end,
    },
}
