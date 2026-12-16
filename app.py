import streamlit as st
import streamlit.components.v1 as components
import urllib.request

st.set_page_config(page_title="Mini Block Builder", layout="wide")

st.title("🧱 Mini 3D Block Builder")
st.write("**Controls:** Click inside the game screen to play. **W A S D** to walk | **Space** to jump | **Left-Click** to break block | **Right-Click** to place block | **1-4** to switch blocks | **ESC** to unlock mouse.")

@st.cache_data
def get_three_js():
    parts = ["https://", "cloudflare.com", "/ajax/libs/", "three.js/", "r128/", "three.min.js"]
    url = "".join(parts)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as response:
        return response.read().decode("utf-8")

three_js_code = get_three_js()

game_html = f"""
<!DOCTYPE html>
<html>
<head>
  <style>
    body {{ margin: 0; overflow: hidden; background-color: #87CEEB; font-family: sans-serif; }}
    #crosshair {{
      position: absolute; top: 50%; left: 50%;
      width: 16px; height: 16px;
      margin-top: -8px; margin-left: -8px;
      color: white; font-size: 20px; text-align: center; line-height: 16px;
      pointer-events: none; text-shadow: 1px 1px 2px black;
    }}
    #hotbar {{
      position: absolute; bottom: 15px; left: 50%;
      transform: translateX(-50%);
      display: flex; gap: 8px;
      background: rgba(0,0,0,0.6); padding: 8px; border-radius: 8px;
    }}
    .slot {{
      width: 55px; height: 55px; border: 3px solid #555;
      display: flex; align-items: center; justify-content: center;
      color: white; font-size: 12px; font-weight: bold; text-align: center;
      border-radius: 4px;
    }}
    .active {{ border-color: #FFD700; transform: scale(1.08); }}
    #instructions {{
      position: absolute; top: 10px; left: 10px;
      background: rgba(0,0,0,0.6); color: white;
      padding: 8px 12px; border-radius: 6px; font-size: 13px;
    }}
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

  <script>
    {three_js_code}
  </script>

  <script>
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x87CEEB);
    scene.fog = new THREE.Fog(0x87CEEB, 15, 55);

    const camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 0.1, 1000);
    const renderer = new THREE.WebGLRenderer({{ antialias: true }});
    renderer.setSize(window.innerWidth, window.innerHeight);
    document.body.appendChild(renderer.domElement);

    // Lighting
    const ambientLight = new THREE.AmbientLight(0xffffff, 0.7);
    scene.add(ambientLight);
    const dirLight = new THREE.DirectionalLight(0xffffff, 0.6);
    dirLight.position.set(10, 20, 10);
    scene.add(dirLight);

    // Block Materials
    const materials = {{
      1: new THREE.MeshLambertMaterial({{ color: 0x4CAF50 }}), // Grass
      2: new THREE.MeshLambertMaterial({{ color: 0x8D6E63 }}), // Dirt
      3: new THREE.MeshLambertMaterial({{ color: 0x9E9E9E }}), // Stone
      4: new THREE.MeshLambertMaterial({{ color: 0xD84315 }})  // Brick
    }};
    let selectedBlock = 1;

    const boxGeo = new THREE.BoxGeometry(1, 1, 1);
    const blocks = [];

    function addBlock(x, y, z, type) {{
      const mesh = new THREE.Mesh(boxGeo, materials[type]);
      mesh.position.set(x, y, z);
      const edges = new THREE.EdgesGeometry(boxGeo);
      const line = new THREE.LineSegments(
        edges,
        new THREE.LineBasicMaterial({{ color: 0x000000, transparent: true, opacity: 0.2 }})
      );
      mesh.add(line);
      scene.add(mesh);
      blocks.push(mesh);
    }}

    // Build initial 16x16 island
    for (let x = -8; x < 8; x++) {{
      for (let z = -8; z < 8; z++) {{
        addBlock(x, 0, z, 1);
        addBlock(x, -1, z, 2);
      }}
    }}

    // Player Movement & Camera
    camera.position.set(0, 2.5, 5);
    let yaw = 0, pitch = -0.25;
    camera.rotation.order = 'YXZ';
    camera.rotation.y = yaw;
    camera.rotation.x = pitch;

    let velocityY = 0;
    let canJump = false;
    const keys = {{}};

    document.body.addEventListener('click', () => {{
      if (document.body.requestPointerLock) {{
        document.body.requestPointerLock();
      }}
    }});

    document.addEventListener('mousemove', (e) => {{
      if (document.pointerLockElement === document.body) {{
        yaw -= e.movementX * 0.002;
        pitch -= e.movementY * 0.002;
        pitch = Math.max(-Math.PI / 2, Math.min(Math.PI / 2, pitch));
        camera.rotation.y = yaw;
        camera.rotation.x = pitch;
      }}
    }});

    document.addEventListener('keydown', (e) => {{
      keys[e.code] = true;
      if (['Digit1', 'Digit2', 'Digit3', 'Digit4'].includes(e.code)) {{
        selectedBlock = parseInt(e.code.replace('Digit', ''));
        document.querySelectorAll('.slot').forEach(s => s.classList.remove('active'));
        document.getElementById('slot' + selectedBlock).classList.add('active');
      }}
    }});
    document.addEventListener('keyup', (e) => {{ keys[e.code] = false; }});

    // Place and Break Blocks
    const raycaster = new THREE.Raycaster();
    window.addEventListener('mousedown', (e) => {{
      if (document.pointerLockElement !== document.body) return;
      raycaster.setFromCamera(new THREE.Vector2(0, 0), camera);
      const hits = raycaster.intersectObjects(blocks);
      if (hits.length > 0 && hits[0].distance < 7) {{
        const hit = hits[0];
        if (e.button === 0) {{
          scene.remove(hit.object);
          blocks.splice(blocks.indexOf(hit.object), 1);
        }} else if (e.button === 2) {{
          const pos = hit.object.position.clone().add(hit.face.normal);
          addBlock(pos.x, pos.y, pos.z, selectedBlock);
        }}
      }}
    }});
    window.addEventListener('contextmenu', e => e.preventDefault());

    // Game Loop
    function animate() {{
      requestAnimationFrame(animate);
      const speed = 0.08;
      const forward = new THREE.Vector3(-Math.sin(yaw), 0, -Math.cos(yaw));
      const right = new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw));

      if (keys['KeyW']) camera.position.addScaledVector(forward, speed);
      if (keys['KeyS']) camera.position.addScaledVector(forward, -speed);
      if (keys['KeyA']) camera.position.addScaledVector(right, -speed);
      if (keys['KeyD']) camera.position.addScaledVector(right, speed);

      if (keys['Space'] && canJump) {{
        velocityY = 0.15;
        canJump = false;
      }}

      velocityY -= 0.008;
      camera.position.y += velocityY;

      if (camera.position.y < 2.2) {{
        camera.position.y = 2.2;
        velocityY = 0;
        canJump = true;
      }}

      renderer.render(scene, camera);
    }}
    animate();

    window.addEventListener('resize', () => {{
      camera.aspect = window.innerWidth / window.innerHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(window.innerWidth, window.innerHeight);
    }});
  </script>
</body>
</html>
"""

components.html(game_html, height=620)

st.markdown("---")
st.markdown("<p style='text-align: center; color: gray;'>Copyright © 2026 Sandeep Kumar. All Rights Reserved.</p>", unsafe_allow_html=True)
