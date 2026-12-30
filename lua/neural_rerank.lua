-- 雾凇拼音神经重排滤镜。
-- 只在首选是整句、且还有其他等长整句候选时，才请求本机服务重排。
-- 服务不可用时保持 Rime 原来的顺序。

local M = {}

local function json_escape(s)
    s = tostring(s or "")
    s = s:gsub("\\", "\\\\"):gsub('"', '\\"'):gsub("\n", "\\n"):gsub("\r", "\\r")
    return s
end

local function build_request(context, current, cands)
    local parts = {}
    for i, text in ipairs(cands) do
        parts[i] = '"' .. json_escape(text) .. '"'
    end
    return string.format(
        '{"context":"%s","current":"%s","candidates":[%s]}',
        json_escape(context),
        json_escape(current),
        table.concat(parts, ",")
    )
end

local function ask_server(payload)
    local tmp = os.tmpname()
    local f = io.open(tmp, "w")
    if not f then
        return nil
    end
    f:write(payload)
    f:close()
    local cmd = string.format(
        "curl -s --max-time 0.12 -H 'Content-Type: application/json' --data-binary @%s http://127.0.0.1:18765/rerank",
        tmp
    )
    local pipe = io.popen(cmd, "r")
    if not pipe then
        os.remove(tmp)
        return nil
    end
    local resp = pipe:read("*a")
    pipe:close()
    os.remove(tmp)
    if not resp or resp == "" then
        return nil
    end
    local best = resp:match('"best"%s*:%s*"(.-)"')
    local promote = resp:match('"promote"%s*:%s*true')
    if promote and best and best ~= "" then
        return best
    end
    return nil
end

function M.func(input, env)
    local ctx = env.engine.context
    local context = ""
    if ctx and ctx.commit_history and not ctx.commit_history:empty() then
        context = ctx.commit_history:latest_text() or ""
    end

    local bucket = {}
    local scanned = 0
    for cand in input:iter() do
        scanned = scanned + 1
        table.insert(bucket, cand)
        if scanned >= 12 then
            break
        end
    end

    local promote_text = nil
    if #bucket >= 2 and bucket[1].type == "sentence" then
        local first_len = utf8.len(bucket[1].text) or 0
        local same = {}
        if first_len >= 4 then
            for _, cand in ipairs(bucket) do
                if (utf8.len(cand.text) or 0) == first_len then
                    table.insert(same, cand.text)
                end
            end
        end
        if #same >= 2 then
            promote_text = ask_server(build_request(context, bucket[1].text, same))
        end
    end

    if promote_text and promote_text ~= bucket[1].text then
        for i, cand in ipairs(bucket) do
            if cand.text == promote_text then
                table.remove(bucket, i)
                table.insert(bucket, 1, cand)
                break
            end
        end
    end

    for _, cand in ipairs(bucket) do
        yield(cand)
    end
    for cand in input:iter() do
        yield(cand)
    end
end

return M
