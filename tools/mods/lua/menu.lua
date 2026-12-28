-- tes3-es: at the main menu, warn when a set of mods loads another English
-- version than its Spanish was made for, an English plugin without its
-- Spanish one, or the Spanish plugins in another order than the one tested
-- (tools/mods/guard.py). Nothing shows when all is right.

local menu = require('openmw.menu')
if menu.getState() ~= menu.STATE.NoGame then
    return
end

local core = require('openmw.core')
local found_vfs, vfs = pcall(require, 'openmw.vfs')
if not found_vfs or not core.contentFiles then
    return
end

local guard = require('scripts.tes3es.@CONTEXT@.guard')
local pins = require('scripts.tes3es.@CONTEXT@.pins')

-- vfs.open returns nil and a message for a file no data folder holds.
local found = guard.warnings(pins, core.contentFiles, function(path)
    return (vfs.open(path))
end)
if #found == 0 then
    return
end

local l10n = core.l10n('@CONTEXT@')
local texts = {}
for _, warning in ipairs(found) do
    texts[#texts + 1] = l10n(warning.key, warning.args)
    print('tes3-es: ' .. texts[#texts])
end

local async = require('openmw.async')
local input = require('openmw.input')
local ui = require('openmw.ui')
local util = require('openmw.util')
local templates = require('openmw.interfaces').MWUI.templates

local WIDTH = 420
local window

local function close()
    if window then
        window:destroy()
        window = nil
    end
end

local function space(size)
    return { props = { size = util.vector2(size, size) } }
end

local function paragraph(text, color)
    return {
        template = templates.textParagraph,
        props = { size = util.vector2(WIDTH, 0), text = text, textColor = color },
    }
end

local rows = { space(8), paragraph(l10n('Title'), templates.textHeader.props.textColor) }
for _, text in ipairs(texts) do
    rows[#rows + 1] = space(8)
    rows[#rows + 1] = paragraph(text)
end
rows[#rows + 1] = space(8)
rows[#rows + 1] = {
    template = templates.box,
    events = { mouseClick = async:callback(close) },
    content = ui.content({
        {
            type = ui.TYPE.Flex,
            props = { horizontal = true },
            content = ui.content({
                space(16),
                { template = templates.textNormal,
                  props = { text = core.l10n('Interface')('OK') } },
                space(16),
            }),
        },
    }),
}
rows[#rows + 1] = space(8)

window = ui.create({
    layer = 'Popup',
    template = templates.boxSolidThick,
    props = {
        anchor = util.vector2(0.5, 0.5),
        relativePosition = util.vector2(0.5, 0.5),
    },
    content = ui.content({
        {
            type = ui.TYPE.Flex,
            props = { horizontal = true },
            content = ui.content({
                space(12),
                { type = ui.TYPE.Flex, content = ui.content(rows) },
                space(12),
            }),
        },
    }),
})

return {
    engineHandlers = {
        onKeyRelease = function(key)
            if key.code == input.KEY.Escape then
                close()
            end
        end,
        onControllerButtonRelease = function(button)
            if button == input.CONTROLLER_BUTTON.B then
                close()
            end
        end,
    },
}
