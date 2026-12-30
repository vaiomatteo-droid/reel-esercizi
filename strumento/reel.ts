// Vertical film of an exercise in a dark studio. crea.py takes the pictures: ?id=..&sex=male&turn=35&title=..&sub=..&sign=..
import * as THREE from 'three'
import { ExercisePlayer } from './player'
const q = new URLSearchParams(location.search)
const [W, H] = [720, 1280]
const canvas = document.getElementById('c') as HTMLCanvasElement
const entry = (await (await fetch('/catalog.json')).json()).find((e: { id: string }) => e.id === q.get('id'))
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const p = new ExercisePlayer(canvas, { data: '', background: 0x07090c, accent: 0xff3b2a }) as any
await p.load(entry.id, q.get('sex') ?? 'male', entry.muscles.map((m: { share: number }) => m.share))
p.pause()
p.resize()
cancelAnimationFrame(p.raf)
p.wake = () => {}
const { scene, renderer, loaded } = p as { scene: THREE.Scene; renderer: THREE.WebGLRenderer; loaded: { group: THREE.Group; body: THREE.BufferGeometry; skin: { clip: { header: { camera: { center: number[]; from: number[]; height: number; width: number } } } } } }
for (const o of [...scene.children]) if ((o as THREE.Light).isLight) scene.remove(o)
renderer.toneMapping = THREE.ACESFilmicToneMapping
renderer.toneMappingExposure = 1.15
renderer.shadowMap.enabled = true
renderer.shadowMap.type = THREE.PCFSoftShadowMap
loaded.group.traverse((o) => {
  if (!(o instanceof THREE.Mesh)) return
  if (o.material instanceof THREE.MeshBasicMaterial) { o.visible = false; return }
  o.castShadow = o.receiveShadow = true
  for (const m of [o.material].flat() as THREE.MeshStandardMaterial[]) {
    if (o.geometry === loaded.body) { m.color.set(0xb9bec5); m.roughness = 0.55 }
    else if (m.color.getHex() === 0x6f93b8) m.color.set(0x23272d)
  }
})
const spot = (color: number, power: number, at: [number, number, number], angle: number, shadow = false) => {
  const l = new THREE.SpotLight(color, power, 0, angle, 0.9, 1.6)
  l.position.set(...at)
  l.target.position.set(0, 0.7, 0)
  if (shadow) { l.castShadow = true; l.shadow.mapSize.set(2048, 2048); l.shadow.radius = 7; l.shadow.bias = -0.0004; l.shadow.normalBias = 0.02; l.shadow.camera.near = 1; l.shadow.camera.far = 9 }
  scene.add(l, l.target)
}
spot(0xfff4e8, 36, [1.1, 4.6, 1.7], 0.5, true)
const cam = loaded.skin.clip.header.camera
const home = Math.atan2(cam.from[0], cam.from[2])
const around = (deg: number, r: number, y: number): [number, number, number] => { const a = home + THREE.MathUtils.degToRad(deg); return [Math.sin(a) * r, y, Math.cos(a) * r] }
spot(0xbfd6ff, 40, around(150, 3.4, 2.7), 0.36)
spot(0xbfd6ff, 26, around(-140, 3.4, 2.4), 0.36)
scene.add(new THREE.HemisphereLight(0x8fa0b5, 0x0a0c10, 0.38))
const ground = new THREE.Mesh(new THREE.CircleGeometry(30, 64), new THREE.MeshStandardMaterial({ color: 0x07080a, roughness: 0.95 }))
ground.rotation.x = -Math.PI / 2
ground.position.y = -0.001
ground.receiveShadow = true
scene.add(ground)
// a soft pool of light behind the body, always opposite to the camera
const glow = document.createElement('canvas')
glow.width = glow.height = 512
const g2 = glow.getContext('2d')!
const fade = g2.createRadialGradient(256, 256, 0, 256, 256, 256)
fade.addColorStop(0, 'rgba(74,92,114,.5)'); fade.addColorStop(0.5, 'rgba(50,62,78,.22)'); fade.addColorStop(1, 'rgba(10,12,16,0)')
g2.fillStyle = fade
g2.fillRect(0, 0, 512, 512)
const back = new THREE.Mesh(new THREE.PlaneGeometry(5, 5.4), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(glow), transparent: true, depthWrite: false, fog: false }))
scene.add(back)

const out = document.createElement('canvas')
out.width = W
out.height = H
const ctx = out.getContext('2d')!
await Promise.all(['700 58px', '600 33px'].map((f) => document.fonts.load(`${f} "Barlow Condensed"`)))
const ease = (t: number) => t * t * (3 - 2 * t)
const step = (a: number, b: number, t: number) => ease(Math.min(1, Math.max(0, (t - a) / (b - a))))
const turn = Number(q.get('turn') ?? 35)
const opacity = [...p.opacity]
// where the body goes during the whole movement
const body: THREE.Vector3[] = []
const middle = new THREE.Vector3()
for (let k = 0; k < 10; k++) {
  p.clock = Math.floor((k * p.frames) / 10)
  p.draw()
  const at = p.loaded.skin.points as Float32Array
  for (let i = 0; i < at.length; i += 3 * 37) body.push(new THREE.Vector3(at[i], at[i + 1], at[i + 2]))
}
for (const v of body) middle.addScaledVector(v, 1 / body.length)
/** t goes from 0 to 1 over the whole film. The last picture runs into the first. */
const shot = (t: number, loops: number) => {
  const mark = step(0.3, 0.4, t) * (1 - step(0.88, 0.98, t))
  p.clock = (t * loops * p.frames) % p.frames
  p.opacity = opacity.map((o: number) => o * mark)
  p.repaint()
  p.draw()
  const a = home + THREE.MathUtils.degToRad(turn) * (step(0.22, 0.5, t) - step(0.72, 1, t))
  const flat = Math.hypot(cam.from[0], cam.from[2])
  const from = new THREE.Vector3(Math.sin(a) * flat, cam.from[1] * 0.55, Math.cos(a) * flat).normalize()
  // wide exercises (on the floor, on machines): closer, and more towards the body than towards the equipment
  const wide = cam.width / cam.height > 0.78
  const right = new THREE.Vector3(0, 1, 0).cross(from).normalize()
  const x = body.map((q) => q.dot(right))
  const [lo, hi] = [Math.min(...x), Math.max(...x)]
  const width = Math.max(cam.width * (wide ? Number(q.get('near') ?? 0.84) : 1.1), (hi - lo) * 1.1)
  const v = p.view({ ...cam, height: cam.height * 1.42, width })
  if (wide) v.target.lerp(middle, 0.42).setY(cam.center[1])
  const now = v.target.dot(right)      // the body never leaves the picture
  const seen = 2 * v.distance * Math.tan(THREE.MathUtils.degToRad(3)) * (W / H)
  const edge = Math.max(0, seen / 2 - (hi - lo) * 0.04)
  v.target.addScaledVector(right, (hi - lo) / 2 > edge ? (hi + lo) / 2 - now : Math.min(lo + edge, Math.max(hi - edge, now)) - now)
  v.from = from
  v.target.y += Number(q.get('up') ?? -0.06)
  p.look(v)
  scene.fog = new THREE.Fog(0x07090c, v.distance + 0.8, v.distance + 4.5)
  back.position.copy(v.target).addScaledVector(from, -2.6)
  back.position.y = v.target.y + 0.35
  back.lookAt(p.camera.position)
  renderer.render(scene, p.camera)
  ctx.drawImage(canvas, 0, 0, W, H)
  ctx.textAlign = 'center'
  ctx.fillStyle = '#fff'
  ctx.font = '700 58px "Barlow Condensed", sans-serif'
  ctx.fillText(q.get('title') ?? entry.name, W / 2, 1112, W - 80)
  if (mark > 0) {
    ctx.globalAlpha = mark
    ctx.fillStyle = '#ff7a6b'
    ctx.font = '600 33px "Barlow Condensed", sans-serif'
    ctx.fillText(q.get('sub') ?? '', W / 2, 1160, W - 80)
    ctx.globalAlpha = 1
  }
  ctx.fillStyle = 'rgba(255,255,255,.62)'
  ctx.font = '600 28px "Barlow Condensed", sans-serif'
  ctx.fillText(q.get('sign') ?? '', W / 2, 112)
  return out.toDataURL('image/jpeg', 0.94)
}
Object.assign(window, { shot, frames: p.frames })
document.title = 'done'
