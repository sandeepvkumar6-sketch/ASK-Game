import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Mini Block Builder", layout="wide")

st.title("🧱 Mini 3D Block Builder")
st.write("**Controls:** Click inside the game screen to play. **W A S D** to walk | **Space** to jump | **Left-Click** to break block | **Right-Click** to place block | **1-4** to switch blocks | **ESC** to unlock mouse.")

game_html = """
<!DOCTYPE html>
<html>
<head>
  <style>
    body { margin: 0; overflow: hidden; background-color: #87CEEB; font-family: sans-serif; user-select: none; }
    canvas { display: block; width: 100vw; height: 100vh; }
    #crosshair {
      position: absolute; top: 50%; left: 50%;
      width: 20px; height: 20px;
      margin-top: -10px; margin-left: -10px;
      color: white; font-size: 22px; text-align: center; line-height: 20px;
      pointer-events: none; text-shadow: 1px 1px 2px black;
    }
    #hotbar {
      position: absolute; bottom: 15px; left: 50%;
      transform: translateX(-50%);
      display: flex; gap: 8px;
      background: rgba(0,0,0,0.65); padding: 8px; border-radius: 8px;
    }
    .slot {
      width: 55px; height: 55px; border: 3px solid #555;
      display: flex; align-items: center; justify-content: center;
      color: white; font-size: 12px; font-weight: bold; text-align: center;
      border-radius: 4px;
    }
    .active { border-color: #FFD700; transform: scale(1.08); }
    #instructions {
      position: absolute; top: 10px; left: 10px;
      background: rgba(0,0,0,0.65); color: white;
      padding: 8px 12px; border-radius: 6px; font-size: 13px;
    }
  </style>
</head>
<body>
  <div id="instructions">Click screen to start! (Press ESC to pause)</div>
  <div id="crosshair">+</div>
  <div id="hotbar">
    <div id="slot1" class="slot active" style="background:#4CAF50;">1<br>Grass</div>
    <div id="slot2" class="slot" style="background:#8D6E63;">2<br>Dirt</div>
    <div id="slot3" class="slot" style="background:#9E9E9E;">3<br>Stone</div>
    <div id="slot4" class="slot" style="background:#D84315;">4<br>Brick</div>
  </div>
  <canvas id="gameCanvas"></canvas>

  <script>
    const canvas = document.getElementById('gameCanvas');
    const ctx = canvas.getContext('2d');

    function resize() {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
    }
    window.addEventListener('resize', resize);
    resize();

    // Block Colors (Top, Side1, Side2)
    const blockPalette = {
      1: { top: '#58C45C', front: '#43A047', side: '#388E3C' }, // Grass
      2: { top: '#8D6E63', front: '#795548', side: '#6D4C41' }, // Dirt
      3: { top: '#BDBDBD', front: '#9E9E9E', side: '#757575' }, // Stone
      4: { top: '#E64A19', front: '#D84315', side: '#BF360C' }  // Brick
    };

    let selectedBlock = 1;
    const world = new Map();

    function key(x, y, z) { return `${x},${y},${z}`; }
    function setBlock(x, y, z, type) { world.set(key(x, y, z), { x, y, z, type }); }
    function delBlock(x, y, z) { world.delete(key(x, y, z)); }

    // Create 14x14 Grass Island
    for (let x = -7; x <= 7; x++) {
      for (let z = -7; z <= 7; z++) {
        setBlock(x, 0, z, 1);
      }
    }
    // Add a starter mini pillar so you see 3D depth right away
    setBlock(0, 1, -2, 4);
    setBlock(1, 1, -2, 3);
    setBlock(0, 2, -2, 4);

    // Player Camera State
    const player = { x: 0, y: 2.5, z: 5, yaw: 0, pitch: -0.25, vy: 0, grounded: false };
    const keys = {};

    canvas.addEventListener('click', () => {
      if (document.pointerLockElement !== canvas) {
        canvas.requestPointerLock();
      }
    });

    document.addEventListener('mousemove', (e) => {
      if (document.pointerLockElement === canvas) {
        player.yaw -= e.movementX * 0.0025;
        player.pitch -= e.movementY * 0.0025;
        player.pitch = Math.max(-1.4, Math.min(1.4, player.pitch));
      }
    });

    document.addEventListener('keydown', (e) => {
      keys[e.code] = true;
      if (['Digit1', 'Digit2', 'Digit3', 'Digit4'].includes(e.code)) {
        selectedBlock = parseInt(e.code.replace('Digit', ''));
        document.querySelectorAll('.slot').forEach(s => s.classList.remove('active'));
        document.getElementById('slot' + selectedBlock).classList.add('active');
      }
    });
    document.addEventListener('keyup', (e) => { keys[e.code] = false; });

    // Raycast for breaking/placing blocks
    function raycast() {
      const dx = -Math.sin(player.yaw) * Math.cos(player.pitch);
      const dy = Math.sin(player.pitch);
      const dz = -Math.cos(player.yaw) * Math.cos(player.pitch);

      let prev = null;
      for (let t = 0.2; t < 7.0; t += 0.05) {
        const bx = Math.round(player.x + dx * t);
        const by = Math.round(player.y + dy * t);
        const bz = Math.round(player.z + dz * t);
        const k = key(bx, by, bz);
        if (world.has(k)) {
          return { hit: { x: bx, y: by, z: bz }, place: prev };
        }
        prev = { x: bx, y: by, z: bz };
      }
      return null;
    }

    window.addEventListener('mousedown', (e) => {
      if (document.pointerLockElement !== canvas) return;
      const target = raycast();
      if (!target) return;
      if (e.button === 0) {
        delBlock(target.hit.x, target.hit.y, target.hit.z);
      } else if (e.button === 2 && target.place) {
        setBlock(target.place.x, target.place.y, target.place.z, selectedBlock);
      }
    });
    window.addEventListener('contextmenu', e => e.preventDefault());

    // 3D Projection Math
    function project(vx, vy, vz) {
      let x = vx - player.x;
      let y = vy - player.y;
      let z = vz - player.z;

      const cosY = Math.cos(-player.yaw), sinY = Math.sin(-player.yaw);
      let rx = x * cosY - z * sinY;
      let rz = x * sinY + z * cosY;

      const cosP = Math.cos(-player.pitch), sinP = Math.sin(-player.pitch);
      let ry = y * cosP - rz * sinP;
      let fz = y * sinP + rz * cosP;

      if (fz >= -0.1) return null; // Behind camera
      const fov = canvas.height * 0.85;
      const sx = canvas.width / 2 + (rx / -fz) * fov;
      const sy = canvas.height / 2 - (ry / -fz) * fov;
      return { sx, sy, depth: -fz };
    }

    const cubeFaces = [
      { dir: [0, 1, 0], shade: 'top',   verts: [[-0.5,0.5,-0.5],[0.5,0.5,-0.5],[0.5,0.5,0.5],[-0.5,0.5,0.5]] },
      { dir: [0,-1, 0], shade: 'side',  verts: [[-0.5,-0.5,0.5],[0.5,-0.5,0.5],[0.5,-0.5,-0.5],[-0.5,-0.5,-0.5]] },
      { dir: [0, 0, 1], shade: 'front', verts: [[-0.5,-0.5,0.5],[-0.5,0.5,0.5],[0.5,0.5,0.5],[0.5,-0.5,0.5]] },
      { dir: [0, 0,-1], shade: 'front', verts: [[0.5,-0.5,-0.5],[0.5,0.5,-0.5],[-0.5,0.5,-0.5],[-0.5,-0.5,-0.5]] },
      { dir: [1, 0, 0], shade: 'side',  verts: [[0.5,-0.5,0.5],[0.5,0.5,0.5],[0.5,0.5,-0.5],[0.5,-0.5,-0.5]] },
      { dir: [-1,0, 0], shade: 'side',  verts: [[-0.5,-0.5,-0.5],[-0.5,0.5,-0.5],[-0.5,0.5,0.5],[-0.5,-0.5,0.5]] }
    ];

    function updateAndRender() {
      // Movement
      const speed = 0.09;
      const fx = -Math.sin(player.yaw), fz = -Math.cos(player.yaw);
      const rx = Math.cos(player.yaw), rz = -Math.sin(player.yaw);

      if (keys['KeyW']) { player.x += fx * speed; player.z += fz * speed; }
      if (keys['KeyS']) { player.x -= fx * speed; player.z -= fz * speed; }
      if (keys['KeyA']) { player.x -= rx * speed; player.z -= rz * speed; }
      if (keys['KeyD']) { player.x += rx * speed; player.z += rz * speed; }

      if (keys['Space'] && player.grounded) {
        player.vy = 0.16;
        player.grounded = false;
      }

      player.vy -= 0.008;
      player.y += player.vy;
      if (player.y < 2.2) {
        player.y = 2.2;
        player.vy = 0;
        player.grounded = true;
      }

      // Clear Sky
      ctx.fillStyle = '#87CEEB';
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      // Collect visible block faces
      const renderList = [];
      const target = raycast();

      world.forEach((b) => {
        const colors = blockPalette[b.type];
        const isTarget = target && target.hit.x === b.x && target.hit.y === b.y && target.hit.z === b.z;

        for (const face of cubeFaces) {
          // Backface culling (skip faces pointing away from camera)
          const cx = b.x + face.dir[0] * 0.5 - player.x;
          const cy = b.y + face.dir[1] * 0.5 - player.y;
          const cz = b.z + face.dir[2] * 0.5 - player.z;
          if (cx * face.dir[0] + cy * face.dir[1] + cz * face.dir[2] >= 0) continue;

          // Neighbor occlusion (skip hidden interior faces)
          if (world.has(key(b.x + face.dir[0], b.y + face.dir[1], b.z + face.dir[2]))) continue;

          const pts = [];
          let avgDepth = 0;
          let valid = true;
          for (const v of face.verts) {
            const p = project(b.x + v[0], b.y + v[1], b.z + v[2]);
            if (!p) { valid = false; break; }
            pts.push(p);
            avgDepth += p.depth;
          }
          if (valid) {
            renderList.push({
              pts,
              depth: avgDepth / 4,
              color: colors[face.shade],
              highlight: isTarget
            });
          }
        }
      });

      // Painter's Algorithm (draw farthest faces first)
      renderList.sort((a, b) => b.depth - a.depth);

      for (const f of renderList) {
        ctx.beginPath();
        ctx.moveTo(f.pts[0].sx, f.pts[0].sy);
        ctx.lineTo(f.pts[1].sx, f.pts[1].sy);
        ctx.lineTo(f.pts[2].sx, f.pts[2].sy);
        ctx.lineTo(f.pts[3].sx, f.pts[3].sy);
        ctx.closePath();
        ctx.fillStyle = f.color;
        ctx.fill();
        ctx.strokeStyle = f.highlight ? '#FFFFFF' : 'rgba(0,0,0,0.22)';
        ctx.lineWidth = f.highlight ? 2.5 : 1;
        ctx.stroke();
      }

      requestAnimationFrame(updateAndRender);
    }

    updateAndRender();
  </script>
</body>
</html>
"""

components.html(game_html, height=620)

st.markdown("---")
st.markdown("<p style='text-align: center; color: gray;'>Copyright © 2026 Sandeep Kumar. All Rights Reserved.</p>", unsafe_allow_html=True)
