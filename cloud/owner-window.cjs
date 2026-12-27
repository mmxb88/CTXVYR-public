// Extracted from the deployed gateway. Supply PILOT_SEEDS explicitly outside Workers.
// Run with node cloud/owner-window.cjs to test against synthetic account data.
const pilot_seeds_default = {};
var MAX_PILOT_WINDOW_MS = 600000;
var MAX_ENDURANCE_MS = 86400000;
var MAX_ENDURANCE_READS = 100;
function pilotMode(env) {
  if (env.PILOT_MODE === undefined || env.PILOT_MODE === "qualification") return "qualification";
  if (env.PILOT_MODE === "owner-endurance") return "owner-endurance";
  return null;
}
function activePilotWindow(env, now = Date.now()) {
  const mode = pilotMode(env);
  // Longer qualification is explicit, owner-only, never open-ended or multi-tenant.
  if (!mode || (mode === "owner-endurance" && Object.keys(env.PILOT_SEEDS ?? pilot_seeds_default).length !== 1)) return null;
  const maxDuration = mode === "owner-endurance" ? MAX_ENDURANCE_MS : MAX_PILOT_WINDOW_MS;
  if (env.PILOT_ENABLED !== "true" ||
      typeof env.PILOT_WINDOW_ID !== "string" || !/^[0-9a-f]{32}$/.test(env.PILOT_WINDOW_ID) ||
      typeof env.PILOT_NOT_BEFORE_MS !== "string" || !/^\d{13}$/.test(env.PILOT_NOT_BEFORE_MS) ||
      typeof env.PILOT_NOT_AFTER_MS !== "string" || !/^\d{13}$/.test(env.PILOT_NOT_AFTER_MS)) return null;
  let start = Number(env.PILOT_NOT_BEFORE_MS), end = Number(env.PILOT_NOT_AFTER_MS);
  // Continuous service, separate daily owner grants. Never extend an existing grant.
  if (env.OWNER_SCHEDULE === "daily-v1") {
    if (mode !== "owner-endurance" || end - start !== MAX_ENDURANCE_MS ||
        !Number.isSafeInteger(now) || now < start) return null;
    start += Math.floor((now - start) / MAX_ENDURANCE_MS) * MAX_ENDURANCE_MS;
    end = start + MAX_ENDURANCE_MS;
    if (end > 9999999999999) return null;
  } else if (env.OWNER_SCHEDULE !== undefined) return null;
  if (!Number.isSafeInteger(start) || !Number.isSafeInteger(end) ||
      end <= start || end - start > maxDuration || now < start || now >= end) return null;
  // Bind to all three values, so a changed time range cannot revive an older grant.
  return { id: (mode === "owner-endurance" ? "endurance:" : "") + env.PILOT_WINDOW_ID + ":" + start + ":" + end, end, mode };
}
function samePilotWindow(env, expected) {
  const current = activePilotWindow(env);
  return !!current && current.id === expected.id;
}
module.exports = { activePilotWindow, samePilotWindow };
if (require.main === module) {
const assert = require('node:assert/strict');
const start=1798355703517, day=86400000;
const env={PILOT_MODE:'owner-endurance', PILOT_ENABLED:'true', PILOT_SEEDS:{owner:{}}, PILOT_WINDOW_ID:'a'.repeat(32), PILOT_NOT_BEFORE_MS:String(start), PILOT_NOT_AFTER_MS:String(start+day)};
const old=activePilotWindow(env,start);
assert(old);
assert.equal(activePilotWindow(env,start+day),null);
env.OWNER_SCHEDULE='daily-v1';
assert.deepEqual(activePilotWindow(env,start+day-1),old);
assert.equal(activePilotWindow(env,start-1),null);
for(let i=1;i<=365;i++){
  const a=activePilotWindow(env,start+i*day);
  assert.equal(a.end,start+(i+1)*day);
  assert.notEqual(a.id,activePilotWindow(env,start+i*day-1).id);
}
for(const change of [{PILOT_ENABLED:'false'},{PILOT_SEEDS:{}},{PILOT_SEEDS:{a:1,b:2}},{PILOT_MODE:'qualification'},{OWNER_SCHEDULE:'unknown'},{PILOT_NOT_AFTER_MS:String(start+day+1)}]) assert.equal(activePilotWindow({...env,...change},start),null);
console.log('Passed 740 assertions');
}
