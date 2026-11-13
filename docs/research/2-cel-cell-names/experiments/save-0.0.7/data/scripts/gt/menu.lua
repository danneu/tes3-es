-- Test driver, menu side: save, list saves, load, quit.
local core = require('openmw.core')
local menu = require('openmw.menu')
local cmd = require('scripts.gt.cmd')

local last
local nextPoll = 0

local function log(...)
    local parts = {}
    for i = 1, select('#', ...) do parts[#parts + 1] = tostring(select(i, ...)) end
    print('GT ' .. table.concat(parts, ' '))
end

local function run(c)
    local w = cmd.words(c.text)
    local op = w[1]
    log('MRUN', c.n, c.text)
    if op == 'save' then
        menu.saveGame(w[2], w[3])
        log('SAVED', w[2], w[3])
    elseif op == 'saves' then
        log('SAVEDIR', menu.getCurrentSaveDir())
        for dir, saves in pairs(menu.getAllSaves()) do
            for slot, s in pairs(saves) do
                log('SAVE', dir, slot, 'desc=[' .. tostring(s.description) .. ']',
                    'player=[' .. tostring(s.playerName) .. ']')
            end
        end
    elseif op == 'load' then
        menu.loadGame(w[2], w[3])
        log('LOADING', w[2], w[3])
    elseif op == 'quit' then
        log('QUIT')
        menu.quit()
    else
        log('FAIL unknown menu op', op)
    end
end

return {
    engineHandlers = {
        onFrame = function()
            local now = core.getRealTime()
            if now < nextPoll then return end
            nextPoll = now + 0.5
            if last == nil then
                last = cmd.maxN()
                log('MENU READY last=' .. last)
                return
            end
            for _, c in ipairs(cmd.read()) do
                if c.n > last then
                    last = c.n
                    if c.target == 'M' then
                        local ok, err = pcall(run, c)
                        if not ok then log('MERROR', c.n, err) end
                    end
                end
            end
        end,
    },
}
