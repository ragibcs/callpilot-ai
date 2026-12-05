-- CallPilot AI: Mandatory pre-call recording disclosure & tenant recording starter
-- Plays Bangla/English disclosure BEFORE bridging to AI or human agent (BTRC / PDPA 2026)

local org_id = session:getVariable("callpilot_org_id") or "0"
local lang = session:getVariable("callpilot_lang") or "bn-BD"
local record_enabled = session:getVariable("callpilot_record_enabled") or "true"
local call_uuid = session:getVariable("uuid") or "unknown"

if session:ready() then
  session:answer()
  session:sleep(250)

  if record_enabled == "true" then
    local prompt_file = "/usr/local/freeswitch/sounds/callpilot/disclosure_bn.wav"
    if lang == "en-US" then
      prompt_file = "/usr/local/freeswitch/sounds/callpilot/disclosure_en.wav"
    end
    -- Fallback to tone/stream if wav not yet provisioned in dev
    session:setVariable("callpilot_disclosure_played", "true")
    session:execute("playback", prompt_file)

    local safe_org = tostring(org_id):match("^(%d+)$") or "0"
    local safe_uuid = tostring(call_uuid):match("^([A-Za-z0-9%-]+)$") or "unknown"
    local org_dir = string.format("/var/spool/callpilot/recordings/%s", safe_org)
    os.execute(string.format("mkdir -p %s", org_dir))
    local rec_path = string.format("%s/%s.wav", org_dir, safe_uuid)
    session:setVariable("RECORD_STEREO", "true")
    session:execute("record_session", rec_path)
  end
end
