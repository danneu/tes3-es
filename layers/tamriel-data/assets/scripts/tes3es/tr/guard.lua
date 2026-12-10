-- tes3-es: what the warning of the Tamriel Rebuilt set finds
-- (tools/mods/guard.py). Pure: it takes the pins, the content list and a
-- file opener, and returns each warning as a catalog key of the Tes3EsTR
-- context with its arguments, so it needs no game to run.

local M = {}

-- Adler-32 in plain arithmetic: every sum stays an exact integer in a
-- double, so it gives Python's zlib.adler32 on LuaJIT and on Lua 5.x.
function M.adler32(bytes)
    local a, b = 1, 0
    for i = 1, #bytes do
        a = (a + bytes:byte(i)) % 65521
        b = (b + a) % 65521
    end
    return b * 65536 + a
end

local function le32(bytes, at)
    local b1, b2, b3, b4 = bytes:byte(at, at + 3)
    return b1 + b2 * 256 + b3 * 65536 + b4 * 16777216
end

-- A file's size and the Adler-32 of its bytes, a plugin's header record
-- alone; nil for what cannot be read.
function M.markers(open, file)
    local handle = open(file.path)
    if not handle then
        return nil, nil
    end
    local size = handle:seek('end')
    handle:seek('set', 0)
    local bytes
    if file.header then
        local head = handle:read(16)
        if head and #head == 16 and head:sub(1, 4) == 'TES3' and size
            and 16 + le32(head, 5) <= size then
            local length = le32(head, 5)
            bytes = length > 0 and head .. (handle:read(length) or '') or head
        end
    else
        bytes = handle:read('*a')
    end
    handle:close()
    return size, bytes and M.adler32(bytes)
end

-- Whether a loaded member's English files are the pinned ones.
local function pinned(open, member)
    for _, file in ipairs(member.files) do
        local size, adler = M.markers(open, file)
        if size ~= file.size or adler ~= file.adler then
            return false, file.path
        end
    end
    return true
end

-- The warnings, in order: a wrong pin and a missing partner for each
-- member whose English plugin loads, then one for a wrong order.
-- `content` is core.contentFiles: has(name) and indexOf(name).
function M.warnings(pins, content, open)
    local found = {}
    local member_of = {}
    for _, member in ipairs(pins.members) do
        member_of[member.spanish] = true
        if content.has(member.english) then
            local ok, file = pinned(open, member)
            if not ok then
                found[#found + 1] = { key = 'WrongPin',
                    args = { file = file, mod = member.mod, spanish = member.spanish } }
            end
            if not content.has(member.spanish) then
                found[#found + 1] = { key = 'NoPartner',
                    args = { english = member.english, spanish = member.spanish } }
            end
        end
    end
    -- Two loaded Spanish plugins out of the install's order, one of them a
    -- member's: the pairs of two others are their own set's matter.
    local loaded = {}
    for _, name in ipairs(pins.order) do
        local at = content.indexOf(name)
        if at then
            loaded[#loaded + 1] = { name = name, at = at }
        end
    end
    local wrong = false
    for i = 1, #loaded do
        for j = i + 1, #loaded do
            if loaded[i].at > loaded[j].at
                and (member_of[loaded[i].name] or member_of[loaded[j].name]) then
                wrong = true
            end
        end
    end
    if wrong then
        local lines = {}
        for _, item in ipairs(loaded) do
            lines[#lines + 1] = '\n- ' .. item.name
        end
        found[#found + 1] = { key = 'WrongOrder', args = { order = table.concat(lines) } }
    end
    return found
end

return M
