-- Reads gt/cmd.txt: lines "<n> <target> <command...>"; returns new ones.
local vfs = require('openmw.vfs')

local M = {}

function M.read()
    local f = vfs.open('gt/cmd.txt')
    if not f then return {} end
    local text = f:read('*a') or ''
    f:close()
    local out = {}
    for line in text:gmatch('[^\r\n]+') do
        local n, target, rest = line:match('^(%d+)%s+(%S+)%s*(.*)$')
        if n then out[#out + 1] = { n = tonumber(n), target = target, text = rest } end
    end
    return out
end

function M.maxN()
    local m = 0
    for _, c in ipairs(M.read()) do if c.n > m then m = c.n end end
    return m
end

function M.words(s)
    local out = {}
    for w in (s .. '|'):gmatch('([^|]*)|') do out[#out + 1] = w end
    return out
end

return M
