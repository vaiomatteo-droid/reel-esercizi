// Vertical film of an exercise in a dark studio. crea.py takes the pictures: ?id=..&sex=male&turn=35&title=..&sub=..&sign=..
import * as THREE from 'three'
import { ExercisePlayer } from './player'
const q = new URLSearchParams(location.search)
const [W, H] = [720, 1280]
const canvas = document.getElementById('c') as HTMLCanvasElement
const entry = (await (await fetch('/catalog.json')).json()).find((e: { id: string }) => e.id === q.get('id'))
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const p = new ExercisePlayer(canvas, { data: '', background: 0x111112, accent: 0xff3b2a }) as any
// our own body (folder corpo) on the joints of the library: same movements, same muscles
// two versions: loose shorts, or short ones (corpo/corto) that leave the thighs in sight
const folder = q.get('short') ? 'corpo/corto' : 'corpo'
const lib = p.library, clipOf = lib.clip.bind(lib)
lib.rig = (name: string) => lib.pair(folder, name)
lib.clip = async (...a: unknown[]) => {
  const clip = await clipOf(...a), rig = await lib.pair(folder, clip.header.rig), under = rig.array('sotto', Uint16Array)
  const group = new Map<number, number>(), old = clip.array('faces', Uint16Array)
  let at = 0
  clip.header.counts.forEach((n: number, g: number) => { if (g) { for (let i = 0; i < n / 3; i++) group.set(old[at + i], g); at += n / 3 } })
  const lists: number[][] = clip.header.counts.map(() => [])
  under.forEach((f: number, i: number) => lists[group.get(f) ?? 0].push(i))
  const faces = new Uint32Array(lists.slice(1).flat()), array = clip.array.bind(clip)
  clip.header.counts = lists.map((l) => l.length * 3)
  clip.array = (key: string, type: any) => (key === 'faces' ? faces : array(key, type))
  return clip
}
await p.load(entry.id, q.get('sex') ?? 'male', entry.muscles.map((m: { share: number }) => m.share))
p.pause()
p.resize()
cancelAnimationFrame(p.raf)
p.wake = () => {}
const { scene, renderer, loaded } = p as { scene: THREE.Scene; renderer: THREE.WebGLRenderer; loaded: { group: THREE.Group; body: THREE.BufferGeometry; skin: any & { clip: { header: { camera: { center: number[]; from: number[]; height: number; width: number } } } } } }
for (const o of [...scene.children]) if ((o as THREE.Light).isLight) scene.remove(o)
// below the shoulder the skin of the armpit stretches straight, instead of swinging around the joint
{
  const skin = loaded.skin, n = skin.arm.length, flags = skin.arm.slice(), none = new Uint8Array(n), round = new Float32Array(n).fill(1), keep = new Float32Array(3 * n), bend = skin.bend.bind(skin)
  const at = (name: string) => skin.joints.find((j: { name: string }) => j.name === name).pivot as THREE.Vector3
  for (const k of ['L', 'R']) {
    const a = at('upper' + k), d = at('fore0' + k).clone().sub(a).normalize(), v = new THREE.Vector3()
    for (let i = 0; i < n; i++) {
      v.fromArray(skin.rest, 3 * i)
      if (Math.sign(v.x) !== Math.sign(a.x)) continue
      const t = v.sub(a).dot(d), f = (x: number) => { const c = Math.min(1, Math.max(0, x)); return c * c * (3 - 2 * c) }
      round[i] = 1 - f((t + 0.015) / 0.055) + f((t - 0.17) / 0.04)
    }
  }
  skin.bend = () => {
    skin.arm.set(flags); bend(); keep.set(skin.points)
    skin.arm.set(none); bend()
    const p = skin.points
    for (let i = 0; i < n; i++) if (flags[i]) for (let c = 3 * i; c < 3 * i + 3; c++) p[c] += round[i] * (keep[c] - p[c])
  }
}
renderer.toneMapping = THREE.ACESFilmicToneMapping
renderer.toneMappingExposure = 1.0
renderer.shadowMap.enabled = true
renderer.shadowMap.type = THREE.PCFSoftShadowMap
const figure = loaded.group.children[0] as THREE.Mesh
{
  const g = figure.geometry, m = p.skinMaterial(null) as THREE.MeshStandardMaterial
  m.roughness = 0.58
  m.color.set(0xffffff)
  // one skin: grey body, black shorts, grey shoes with red soles. uv holds cloth and shoe
  const count = g.getAttribute('position').count, high = new Float32Array(count), rest = loaded.skin.rest as Float32Array, weld = loaded.skin.weld as Uint16Array
  for (let i = 0; i < count; i++) high[i] = rest[3 * weld[i] + 1]
  g.setAttribute('high', new THREE.BufferAttribute(high, 1))
  const before = m.onBeforeCompile
  m.onBeforeCompile = (shader, r) => {
    before.call(m, shader, r)
    shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nattribute float high;\nvarying float vHigh;\nvarying vec2 vKind;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvHigh = high;\nvKind = uv;')
    shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vHigh;\nvarying vec2 vKind;')
      .replace('#include <map_fragment>', `#include <map_fragment>
        vec2 soft = fwidth(vKind) * 0.8 + 0.0001;
        float cloth = smoothstep(0.5 - soft.x, 0.5 + soft.x, vKind.x);
        float shoe = smoothstep(0.5 - soft.y, 0.5 + soft.y, vKind.y);
        vec3 base = mix(vec3(0.27), vec3(0.16, 0.163, 0.17), shoe);
        base = mix(vec3(0.42, 0.012, 0.014), base, smoothstep(0.018, 0.0205, vHigh));
        diffuseColor.rgb = mix(base, vec3(0.0125, 0.013, 0.0145), cloth);`)
      .replace('mix(diffuseColor.rgb, paint_tint, paint_most * mark)', 'mix(diffuseColor.rgb, paint_tint * mix(0.85, 0.5, cloth), mix(0.72, 0.6, cloth) * mark * (1.0 - shoe))')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, 0.9, max(cloth, shoe));')
  }
  figure.material = m
  figure.castShadow = figure.receiveShadow = true
}
loaded.group.traverse((o) => {
  if (!(o instanceof THREE.Mesh) || o === figure) return
  if (o.material instanceof THREE.MeshBasicMaterial) { o.visible = false; return }
  o.castShadow = o.receiveShadow = true
  for (const m of [o.material].flat() as THREE.MeshStandardMaterial[]) {
    if (m.color.getHex() === 0x6f93b8) m.color.set(0x23272d)
    const hsl = { h: 0, s: 0, l: 0 }
    m.color.getHSL(hsl)
    if (hsl.l > 0.3) m.color.multiplyScalar(0.5)
  }
})
const cam = loaded.skin.clip.header.camera
// the lights go up with exercises that go high, like pull-ups
const lift = Math.max(0, cam.center[1] - 0.95)
const spot = (color: number, power: number, at: [number, number, number], angle: number, shadow = false) => {
  const l = new THREE.SpotLight(color, power, 0, angle, 1, 1.6)
  l.position.set(at[0], at[1] + lift, at[2])
  l.target.position.set(0, 0.8 + lift, 0)
  if (shadow) { l.castShadow = true; l.shadow.mapSize.set(4096, 4096); l.shadow.radius = 14; l.shadow.intensity = 0.72; l.shadow.blurSamples = 25; l.shadow.bias = -0.0009; l.shadow.normalBias = 0.05; l.shadow.camera.near = 1; l.shadow.camera.far = 9 }
  scene.add(l, l.target)
}
const home = Math.atan2(cam.from[0], cam.from[2]) + THREE.MathUtils.degToRad(Number(q.get('start') ?? 0))
const around = (deg: number, r: number, y: number): [number, number, number] => { const a = home + THREE.MathUtils.degToRad(deg); return [Math.sin(a) * r, y, Math.cos(a) * r] }
spot(0xffffff, 62, around(62, 3.0, 3.7), 0.42, true)
spot(0xffffff, 7, around(-40, 4, 1.8), 0.6)
spot(0xffffff, 26, around(150, 3.4, 2.7), 0.36)
spot(0xffffff, 18, around(-140, 3.4, 2.4), 0.36)
scene.add(new THREE.HemisphereLight(0xffffff, 0x2a2a2a, 0.3))
const ground = new THREE.Mesh(new THREE.CircleGeometry(30, 64), new THREE.MeshStandardMaterial({ color: 0x1d1d1e, roughness: 1 }))
ground.rotation.x = -Math.PI / 2
ground.position.y = -0.001
ground.receiveShadow = true
scene.add(ground)
// a soft pool of light behind the body, always opposite to the camera
const glow = document.createElement('canvas')
glow.width = glow.height = 512
const g2 = glow.getContext('2d')!
const fade = g2.createRadialGradient(256, 256, 0, 256, 256, 256)
fade.addColorStop(0, 'rgba(110,110,112,.5)'); fade.addColorStop(0.5, 'rgba(70,70,72,.24)'); fade.addColorStop(1, 'rgba(14,14,14,0)')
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
  scene.fog = new THREE.Fog(0x111112, v.distance + 0.6, v.distance + 5)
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
