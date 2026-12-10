-- tes3-es: at the main menu, warn when the Tamriel Rebuilt set loads
-- another English version than its Spanish was made for, an English plugin
-- without its Spanish one, or the Spanish plugins in another order than
-- the one tested (tools/mods/guard.py). Nothing shows when all is right.

local menu = require('openmw.menu')
if menu.getState() ~= menu.STATE.NoGame then
    return
end

local core = require('openmw.core')
local found_vfs, vfs = pcall(require, 'openmw.vfs')
if not found_vfs or not core.contentFiles then
    return
end

local guard = require('scripts.tes3es.tr.guard')
local pins = require('scripts.tes3es.tr.pins')

-- vfs.open returns nil and a message for a file no data folder holds.
local found = guard.warnings(pins, core.contentFiles, function(path)
    return (vfs.open(path))
end)
if #found == 0 then
    return
end

local l10n = core.l10n('Tes3EsTR')
local title = l10n('Title')

-- Tamriel_Data's own popup, which its version warning uses; a plain
-- message when it is not there.
local found_popup, menu_popup = pcall(require, 'scripts.TamrielData.utils.menu_popup')
if not found_popup or type(menu_popup) ~= 'table' then
    local ui = require('openmw.ui')
    for _, warning in ipairs(found) do
        ui.showMessage(title .. ': ' .. l10n(warning.key, warning.args))
    end
    return
end

local popups = {}
for _, warning in ipairs(found) do
    popups[#popups + 1] = menu_popup.popup(title, l10n(warning.key, warning.args))
end

return {
    engineHandlers = menu_popup.getKeyEventHandlersForClosingPopups(popups)
}
