// Exercise the actual browser event handlers, HTTP watchdog and Gazebo controller.
// Run against one fresh headless scripts/run_teleop session.
const {chromium} = require('playwright')
const assert = require('node:assert/strict')
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms))
const wrap = a => Math.atan2(Math.sin(a), Math.cos(a))

async function exercise(browser) {
  const page = await browser.newPage()
  let state = {}
  await page.addInitScript(() => {
    window.pads = []
    Object.defineProperty(navigator, 'getGamepads', {value: () => window.pads})
  })
  page.on('response', async response => {
    if (response.url().endsWith('/drive') && response.ok()) {
      try { state = await response.json() } catch { /* browser closing */ }
    }
  })
  await page.goto('http://127.0.0.1:8765/')
  const wait = async test => {
    const deadline = Date.now() + 25000
    while (!test(state)) {
      if (Date.now() > deadline) throw Error('Timed out at ' + JSON.stringify(state))
      await sleep(20)
    }
    return state
  }
  const pad = (axes, enable = true) => page.evaluate(({axes, enable}) => {
    window.pads = axes ? [{connected:true,index:0,mapping:'standard',axes,
                          buttons:[{},{},{},{},{pressed:enable}]}] : []
  }, {axes, enable})
  const ready = () => wait(s => s.armed && s.phase === 'hold' && s.input === 'neutral')
  const settle = async (start, stop, axis, sign, label) => {
    assert(stop.zero_at >= start.t)
    const end = await wait(s => s.phase === 'hold' && s.steps > start.steps)
    const after = await wait(s => s.t >= end.t + .5)
    const a = start.yaw + axis * Math.PI / 2
    const delta = axis === 2 ? wrap(end.yaw - start.yaw) :
      (end.x - start.x) * Math.cos(a) + (end.y - start.y) * Math.sin(a)
    const drift = Math.hypot(after.x - end.x, after.y - end.y)
    const turn = Math.abs(wrap(after.yaw - end.yaw))
    console.log(label, 'delta', delta.toFixed(5), 'stop_s', (end.t - stop.zero_at).toFixed(3),
                'drift_m', drift.toFixed(6), 'drift_rad', turn.toFixed(6), 'steps', end.steps, 'cause', stop.reason)
    assert(sign * delta >= (axis === 2 ? .05 : .025))
    assert(end.t - stop.zero_at <= 5.5 && drift < .005 && turn < .01)
  }
  // Let the new browser finish starting up before sending the first input.
  await ready()
  await sleep(3000)
  await ready()
  for (const key of process.argv[2] || 'WSADQEwsadqe') {
    const index = 'WSADQE'.indexOf(key.toUpperCase())
    const axis = index >> 1, sign = index % 2 ? -1 : 1
    const start = await ready()
    const joy = key === key.toLowerCase()
    const axes = [0,0,0]
    axes[[1,0,2][axis]] = -sign
    console.log('request', key, start.t.toFixed(3))
    if (joy) {
      await pad(axes, false)
      await wait(s => s.t > start.t + .25)
      assert(state.phase === 'hold' && state.input === 'neutral')
      await pad(axes)
    } else await page.keyboard.down('Key' + key)
    const moving = await wait(s => s.input === (joy ? 'gamepad' : 'keyboard') &&
      s.command[axis] * sign > 0 && s.phase !== 'hold')
    await wait(s => s.t > moving.t + 1.1)
    if (key === 'q') await pad(null)
    else if (joy) await pad(axes, false)
    else if (key === 'S') {
      await page.keyboard.down('Space')
      await wait(s => s.input === 'stop')
      await page.keyboard.up('Space')
      await page.keyboard.up('KeyS')
    } else if (key === 'A') {
      await page.route('**/drive', route => route.abort())
      await sleep(650)
      await page.unroute('**/drive')
      await page.keyboard.up('KeyA')
    } else if (key === 'D') {
      await page.evaluate(() => window.dispatchEvent(new Event('blur')))
      await page.keyboard.up('KeyD')
    } else await page.keyboard.up('Key' + key)
    const stop = await wait(s => s.command.every(v => v === 0))
    const cause = key === 'A' ? 'timeout' : 'SDq'.includes(key) ? 'stop' : 'neutral'
    assert.equal(stop.reason, cause, key + ' stop reason')
    await settle(start, stop, axis, sign, key)
  }
  if (!process.argv[2]) {
    const start = await ready()
    await page.keyboard.down('KeyW')
    await wait(s => s.steps >= start.steps + 1)
    await page.keyboard.up('KeyW')
    await page.keyboard.down('KeyS')
    await wait(s => s.command[0] < 0 && s.phase === 'closing')
    const peak = await wait(s => s.steps >= start.steps + 3)
    const progress = (peak.x - start.x) * Math.cos(start.yaw) + (peak.y - start.y) * Math.sin(start.yaw)
    console.log('before reversal', progress.toFixed(5))
    assert(progress > .1)
    await wait(s => s.steps >= peak.steps + 1 && s.phase === 'stride')
    await page.keyboard.up('KeyS')
    const stop = await wait(s => s.command[0] === 0)
    assert.equal(stop.reason, 'neutral')
    await settle(peak, stop, 0, -1, 'live reversal')
  }
  await page.click('#finish')
  await page.waitForTimeout(300)
  console.log('PASS')
}

;(async () => {
  const browser = await chromium.launch({channel:process.env.BROWSER_CHANNEL || undefined})
  try { await exercise(browser) } finally { await browser.close() }
})().catch(e => { console.error(e); process.exitCode = 1 })
