-- Keeps the scene's NPC standing where global.lua put it: without AI
-- packages it neither wanders off nor walks up to the player.
local I = require('openmw.interfaces')

return {
    engineHandlers = {
        onUpdate = function()
            I.AI.removePackages()
        end,
    },
}
