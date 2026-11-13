-- Test driver, player side. Polls gt/cmd.txt for "<n> P cmd|arg|arg".
local core = require('openmw.core')
local self = require('openmw.self')
local nearby = require('openmw.nearby')
local types = require('openmw.types')
local camera = require('openmw.camera')
local I = require('openmw.interfaces')
local cmd = require('scripts.gt.cmd')

local last
local nextPoll = 0
local lastCellKey

local function log(...)
    local parts = {}
    for i = 1, select('#', ...) do parts[#parts + 1] = tostring(select(i, ...)) end
    print('GT ' .. table.concat(parts, ' '))
end

local function cellInfo(c)
    if not c then return 'nil' end
    return string.format('name=[%s] id=[%s] display=[%s] ext=%s grid=%s,%s region=[%s]',
        c.name, c.id, c.displayName, tostring(c.isExterior), tostring(c.gridX), tostring(c.gridY),
        tostring(c.region))
end

local function countList(list, label)
    local counts = {}
    local n = 0
    for _, o in ipairs(list) do
        counts[o.recordId] = (counts[o.recordId] or 0) + 1
        n = n + 1
    end
    local keys = {}
    for k in pairs(counts) do keys[#keys + 1] = k end
    table.sort(keys)
    local parts = {}
    for _, k in ipairs(keys) do parts[#parts + 1] = k .. 'x' .. counts[k] end
    log(label, 'total=' .. n, table.concat(parts, ', '))
end

local function findNear(list, id)
    id = id:lower()
    for _, o in ipairs(list) do
        if o.recordId == id then return o end
    end
end

local function report()
    log('CELL', cellInfo(self.cell))
    log('POS', self.position)
    countList(nearby.actors, 'ACTORS')
    countList(nearby.items, 'ITEMS')
    countList(nearby.containers, 'CONTAINERS')
    countList(nearby.activators, 'ACTIVATORS')
    countList(nearby.doors, 'DOORS')
    for _, d in ipairs(nearby.doors) do
        if types.Door.isTeleport(d) then
            local dc = types.Door.destCell(d)
            log('DOOR', d.recordId, d.position, '->', cellInfo(dc))
        end
    end
    local factions = types.NPC.getFactions(self)
    for _, f in ipairs(factions) do log('FACTION', f, types.NPC.getFactionRank(self, f)) end
end

local function run(c)
    local w = cmd.words(c.text)
    local op = w[1]
    log('RUN', c.n, c.text)
    if op == 'report' then
        report()
    elseif op == 'door' then
        for _, d in ipairs(nearby.doors) do
            local dc = types.Door.isTeleport(d) and types.Door.destCell(d)
            if dc and dc.name == w[2] then
                log('ACTIVATE door', d.recordId, d.position)
                core.sendGlobalEvent('GT_Activate', { obj = d, actor = self.object })
                return
            end
        end
        log('FAIL no door to', w[2])
    elseif op == 'neardoor' then
        for _, d in ipairs(nearby.doors) do
            local dc = types.Door.isTeleport(d) and types.Door.destCell(d)
            if dc and dc.name == w[2] then
                core.sendGlobalEvent('GT_Near', { obj = d, actor = self.object, dist = tonumber(w[3] or '120'), axis = w[4] })
                return
            end
        end
        log('FAIL no door to', w[2])
    elseif op == 'near' then
        local o = findNear(nearby.actors, w[2]) or findNear(nearby.doors, w[2])
        if not o then return log('FAIL no object', w[2]) end
        core.sendGlobalEvent('GT_Near', { obj = o, actor = self.object, dist = tonumber(w[3] or '120') })
    elseif op == 'tpcell' then
        core.sendGlobalEvent('GT_TpCell', { actor = self.object, cell = w[2],
            x = tonumber(w[3]), y = tonumber(w[4]), z = tonumber(w[5]) })
    elseif op == 'tpext' then
        core.sendGlobalEvent('GT_TpExt', { actor = self.object, x = tonumber(w[2]), y = tonumber(w[3]),
            z = tonumber(w[4]) })
    elseif op == 'find' then
        local id = w[2]:lower()
        for _, list in ipairs({ nearby.items, nearby.activators, nearby.actors, nearby.containers, nearby.doors }) do
            for _, o in ipairs(list) do
                if o.recordId == id then
                    log('FOUND', o.recordId, o.position, 'owner=' .. tostring(o.owner and o.owner.recordId))
                end
            end
        end
    elseif op == 'fp' then
        camera.setMode(camera.MODE.FirstPerson)
    elseif op == 'pitch' then
        camera.setPitch(tonumber(w[2]))
    elseif op == 'mode' then
        local target
        if w[3] and w[3] ~= '' then
            target = findNear(nearby.actors, w[3])
            if not target then return log('FAIL no actor', w[3]) end
        end
        local windows
        if w[4] then windows = { w[4] } end
        I.UI.setMode(w[2], { target = target, windows = windows })
        log('MODE', w[2])
    elseif op == 'nomode' then
        I.UI.setMode()
    elseif op == 'topic' then
        types.Player.addTopic(self, w[2])
        log('TOPIC added', w[2])
    elseif op == 'join' then
        types.NPC.joinFaction(self, w[2])
        log('JOINED', w[2], types.NPC.getFactionRank(self, w[2]))
    elseif op == 'travel' then
        local a = findNear(nearby.actors, w[2])
        if not a then return log('FAIL no actor', w[2]) end
        for i, t in ipairs(types.NPC.record(a).travelDestinations or {}) do
            log('TRAVELDEST', i, t.cellId or '', t.position or '')
        end
    elseif op == 'activate' then
        local o = findNear(nearby.doors, w[2]) or findNear(nearby.activators, w[2])
        if not o then return log('FAIL no object', w[2]) end
        core.sendGlobalEvent('GT_Activate', { obj = o, actor = self.object })
    elseif op == 'doors' then
        for _, d in ipairs(nearby.doors) do
            if types.Door.isTeleport(d) then
                local ok, dc = pcall(types.Door.destCell, d)
                if ok then
                    log('DOOROK', d.recordId, d.position, '->', dc.id)
                else
                    log('DOORBAD', d.recordId, d.position, '-> ' .. tostring(dc):gsub('Cell does not exist', 'missing cell'))
                end
            end
        end
    elseif op == 'inv' then
        local parts = {}
        for _, it in ipairs(types.Actor.inventory(self):getAll()) do parts[#parts + 1] = it.recordId .. 'x' .. it.count end
        log('INV', table.concat(parts, ', '))
    elseif op == 'drop' then
        core.sendGlobalEvent('GT_Drop', { actor = self.object, id = w[2] })
    elseif op == 'pickup' then
        local o = findNear(nearby.items, w[2])
        if not o then return log('FAIL no item', w[2]) end
        core.sendGlobalEvent('GT_Pickup', { actor = self.object, obj = o })
    elseif op == 'cont' or op == 'take' then
        local c = findNear(nearby.containers, w[2])
        if not c then return log('FAIL no container', w[2]) end
        core.sendGlobalEvent('GT_Cont', { actor = self.object, obj = c, take = (op == 'take') and w[3] or nil })
    elseif op == 'quest' then
        core.sendGlobalEvent('GT_Quest', { actor = self.object, qid = w[2], stage = tonumber(w[3]) })
    elseif op == 'journal' then
        local j = types.Player.journal(self)
        for i, e in ipairs(j.journalTextEntries) do
            log('JENTRY', i, tostring(e.questId), e.id, e.text)
        end
        for name, t in pairs(j.topics) do
            log('JTOPIC', name, #t.entries)
        end
        for id, q in pairs(types.Player.quests(self)) do
            log('QUEST', id, q.stage, tostring(q.finished))
        end
    else
        log('FAIL unknown', op)
    end
end

return {
    engineHandlers = {
        onFrame = function()
            local key = self.cell and self.cell.id
            if key ~= lastCellKey then
                lastCellKey = key
                log('CELLCHANGE', cellInfo(self.cell))
            end
            local now = core.getRealTime()
            if now < nextPoll then return end
            nextPoll = now + 0.5
            if last == nil then
                last = cmd.maxN()
                log('READY last=' .. last)
                return
            end
            for _, c in ipairs(cmd.read()) do
                if c.n > last and c.target == 'P' then
                    last = c.n
                    local ok, err = pcall(run, c)
                    if not ok then log('ERROR', c.n, err) end
                elseif c.n > last then
                    last = c.n
                end
            end
        end,
    },
}
