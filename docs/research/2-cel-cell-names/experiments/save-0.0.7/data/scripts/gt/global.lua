-- Test driver, global side: moves and activations the player script asks for.
local util = require('openmw.util')
local world = require('openmw.world')
local types = require('openmw.types')

local function log(...)
    local parts = {}
    for i = 1, select('#', ...) do parts[#parts + 1] = tostring(select(i, ...)) end
    print('GT ' .. table.concat(parts, ' '))
end

return {
    eventHandlers = {
        GT_Activate = function(e)
            e.obj:activateBy(e.actor)
            log('ACTIVATED', e.obj.recordId)
        end,
        GT_Near = function(e)
            -- Stand `dist` units in front of the object, facing it.
            local o = e.obj
            local axes = { y = util.vector3(0, 1, 0), ['-y'] = util.vector3(0, -1, 0),
                x = util.vector3(1, 0, 0), ['-x'] = util.vector3(-1, 0, 0) }
            local fwd = o.rotation:apply(axes[e.axis or 'y'])
            local at = o.position + util.vector3(fwd.x, fwd.y, 0):normalize() * e.dist
            local d = o.position - at
            local yaw = math.atan2(d.x, d.y)
            e.actor:teleport(o.cell, at, { rotation = util.transform.rotateZ(yaw), onGround = true })
            log('NEAR', o.recordId, at, 'yaw', yaw)
        end,
        GT_TpCell = function(e)
            local cell = world.getCellByName(e.cell)
            local pos = util.vector3(e.x or 0, e.y or 0, e.z or 0)
            e.actor:teleport(cell, pos, { onGround = true })
            log('TPCELL', e.cell, pos)
        end,
        GT_Drop = function(e)
            local inv = types.Actor.inventory(e.actor)
            local it = inv:find(e.id)
            if not it then return log('FAIL drop: not in inventory', e.id) end
            local one = it.count > 1 and it:split(1) or it
            local fwd = e.actor.rotation:apply(util.vector3(0, 1, 0))
            local at = e.actor.position + util.vector3(fwd.x, fwd.y, 0):normalize() * 60 + util.vector3(0, 0, 40)
            one:teleport(e.actor.cell, at, { onGround = true })
            log('DROPPED', e.id, 'at', at, 'cell', e.actor.cell.id)
        end,
        GT_Pickup = function(e)
            local pos = e.obj.position
            e.obj:moveInto(types.Actor.inventory(e.actor))
            log('PICKEDUP', e.obj.recordId, 'from', pos)
        end,
        GT_Cont = function(e)
            local inv = types.Container.inventory(e.obj)
            if not inv:isResolved() then inv:resolve() end
            local parts = {}
            for _, it in ipairs(inv:getAll()) do parts[#parts + 1] = it.recordId .. 'x' .. it.count end
            log('CONTENTS', e.obj.recordId, e.obj.position, table.concat(parts, ', '))
            if e.take then
                local it = inv:find(e.take)
                if not it then return log('FAIL take: not in container', e.take) end
                it:moveInto(types.Actor.inventory(e.actor))
                log('TOOK', e.take, 'x' .. it.count, 'from', e.obj.recordId)
            end
        end,
        GT_Quest = function(e)
            types.Player.quests(e.actor)[e.qid]:addJournalEntry(e.stage, e.actor)
            log('QUESTSET', e.qid, e.stage)
        end,
        GT_TpExt = function(e)
            local pos = util.vector3(e.x, e.y, e.z or 0)
            local cell = world.getExteriorCell(math.floor(e.x / 8192), math.floor(e.y / 8192))
            e.actor:teleport(cell, pos, { onGround = true })
            log('TPEXT', cell.name, pos)
        end,
    },
}
