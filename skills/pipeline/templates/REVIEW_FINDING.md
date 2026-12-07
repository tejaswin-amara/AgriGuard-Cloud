# Review finding format

Review the code the change touches, not only the diff. Cover bugs, security, real load, missing tests, speed and what to cut. Verdict first, then findings ranked **Must fix**, **Should fix**, **Nice to have**.

## <Must fix | Should fix | Nice to have>: <short title>

- **Where:** `path/file.ext:line`
- **What the code does:**
- **What goes wrong:** <concrete failure or exploit, with a trigger condition>
- **Fix:** <minimal change or snippet>
- **If we skip it:** <consequence>
- **Evidence:** <test, command output or trace>

## Verdict

<Ship | Ship after fixes | Do not ship>. Fix first: <finding>.
