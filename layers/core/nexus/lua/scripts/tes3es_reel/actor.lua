-- Keeps a shot's NPC standing where global.lua put it: without AI
-- packages it neither wanders off nor walks up to the player. An NPC told
-- to travel walks to its point in a straight line, steered here rather
-- than by an AI Travel package, which follows the pathgrid and drifts off
-- the line. The world stays paused until the shot starts, so it sets off
-- with the shot.
local I = require('openmw.interfaces')
local self = require('openmw.self')
local util = require('openmw.util')

local ARRIVE = 40   -- units from the point that count as reaching it
local TURN = 1.5    -- radians a second it turns at most

local target

-- An angle as the shortest turn, in [-pi, pi).
local function wrap(a)
    return (a + math.pi) % (2 * math.pi) - math.pi
end

return {
    engineHandlers = {
        onUpdate = function(dt)
            I.AI.removePackages()
            if not target then return end
            local d = util.vector3(target.x, target.y, self.position.z) - self.position
            if d:length() < ARRIVE then
                self.controls.movement = 0
                self.controls.yawChange = 0
                target = nil
                return
            end
            local turn = wrap(math.atan2(d.x, d.y) - self.rotation:getYaw())
            self.controls.yawChange = math.min(math.max(turn, -TURN * dt), TURN * dt)
            self.controls.run = false
            self.controls.movement = 1
        end,
    },
    eventHandlers = {
        TES3ES_ReelTravel = function(e)
            target = util.vector3(e.to[1], e.to[2], e.to[3])
        end,
    },
}
