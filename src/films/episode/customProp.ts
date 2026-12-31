import * as THREE from 'three';

export interface CustomPropRig {
  group: THREE.Group;
  update: (state: string, p: number, t: number, word: string) => void;
}

// Generate a procedural high-res woven optic-yellow tennis felt texture + matching bump map
function makeFeltTextures(isFuzzy: boolean): { map: THREE.CanvasTexture; bump: THREE.CanvasTexture } {
  const S = 512;
  const cColor = document.createElement('canvas');
  cColor.width = S;
  cColor.height = S;
  const ctx = cColor.getContext('2d')!;

  const cBump = document.createElement('canvas');
  cBump.width = S;
  cBump.height = S;
  const btx = cBump.getContext('2d')!;

  // Base optic yellow-green (authentic Championship tennis ball shade)
  ctx.fillStyle = isFuzzy ? '#c9e629' : '#e5c71a';
  ctx.fillRect(0, 0, S, S);
  btx.fillStyle = '#808080';
  btx.fillRect(0, 0, S, S);

  if (isFuzzy) {
    // Seeded pseudo-random fuzzy felt micro-fibers
    let seed = 4219;
    const rand = () => {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    };
    // Soft felt tonal mottling
    for (let i = 0; i < 650; i++) {
      const x = rand() * S;
      const y = rand() * S;
      const r = 3 + rand() * 8;
      ctx.fillStyle = rand() > 0.5 ? 'rgba(225,248,95,0.22)' : 'rgba(155,186,18,0.20)';
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.fill();
    }
    // Thousands of fine woven fuzz strands for real close-up texture
    for (let i = 0; i < 5500; i++) {
      const x = rand() * S;
      const y = rand() * S;
      const len = 3 + rand() * 6;
      const ang = rand() * Math.PI * 2;
      const x2 = x + Math.cos(ang) * len;
      const y2 = y + Math.sin(ang) * len;
      ctx.strokeStyle = rand() > 0.45 ? 'rgba(240,255,150,0.42)' : 'rgba(130,160,12,0.34)';
      ctx.lineWidth = 1.2 + rand() * 1.1;
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x2, y2);
      ctx.stroke();

      const gv = Math.floor(70 + rand() * 145);
      btx.strokeStyle = `rgb(${gv},${gv},${gv})`;
      btx.lineWidth = 1.4;
      btx.beginPath();
      btx.moveTo(x, y);
      btx.lineTo(x2, y2);
      btx.stroke();
    }
  } else {
    // Subtle glossy rubber grain for smooth ball
    ctx.fillStyle = 'rgba(255,255,255,0.08)';
    ctx.fillRect(0, 0, S, S);
  }

  const map = new THREE.CanvasTexture(cColor);
  map.colorSpace = THREE.SRGBColorSpace;
  map.wrapS = THREE.RepeatWrapping;
  map.wrapT = THREE.RepeatWrapping;
  map.anisotropy = 4;

  const bump = new THREE.CanvasTexture(cBump);
  bump.wrapS = THREE.RepeatWrapping;
  bump.wrapT = THREE.RepeatWrapping;
  bump.anisotropy = 4;

  return { map, bump };
}

// Authentic 3D parametric tennis ball hourglass seam curve
function makeSeamCurve(radius: number): THREE.CatmullRomCurve3 {
  const a = 0.44 * radius;
  const b = 0.56 * radius;
  const pts: THREE.Vector3[] = [];
  const N = 96;
  for (let i = 0; i < N; i++) {
    const t = (i / N) * Math.PI * 2;
    const x = a * Math.cos(t) + b * Math.cos(3 * t);
    const y = a * Math.sin(t) - b * Math.sin(3 * t);
    const z = 2 * Math.sqrt(a * b) * Math.sin(2 * t);
    pts.push(new THREE.Vector3(x, y, z).normalize().multiplyScalar(radius * 1.008));
  }
  return new THREE.CatmullRomCurve3(pts, true);
}

// Soft velvet Fresnel-like fuzz rim shader for authentic backlit tennis fuzz halo
function makeFuzzHaloMaterial(): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    side: THREE.FrontSide,
    uniforms: {
      uColor: { value: new THREE.Color('#e4f97a') },
    },
    vertexShader: `
      varying vec3 vNormal;
      varying vec3 vViewDir;
      void main() {
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vNormal = normalize(normalMatrix * normal);
        vViewDir = normalize(-mv.xyz);
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: `
      uniform vec3 uColor;
      varying vec3 vNormal;
      varying vec3 vViewDir;
      void main() {
        float rim = 1.0 - max(dot(vNormal, vViewDir), 0.0);
        float glow = pow(rim, 2.2) * 0.68;
        gl_FragColor = vec4(uColor, glow);
      }
    `,
  });
}

export function buildCustomProp(parent: THREE.Object3D): CustomPropRig {
  const group = new THREE.Group();
  parent.add(group);

  // Court Materials
  const greenOutMat = new THREE.MeshStandardMaterial({ color: '#15803d', roughness: 0.86 });
  const blueCourtMat = new THREE.MeshStandardMaterial({ color: '#1d4ed8', roughness: 0.78 });
  const lineMat = new THREE.MeshStandardMaterial({ color: '#f8fafc', roughness: 0.55 });
  const seamGrooveMat = new THREE.MeshStandardMaterial({ color: '#f1f5f9', roughness: 0.65 });
  const netMat = new THREE.MeshStandardMaterial({ color: '#e2e8f0', roughness: 0.6, transparent: true, opacity: 0.82 });
  const postMat = new THREE.MeshStandardMaterial({ color: '#1e293b', metalness: 0.72, roughness: 0.3 });
  const redFlowMat = new THREE.MeshBasicMaterial({ color: '#ef4444', transparent: true, opacity: 0.84 });
  const cyanFlowMat = new THREE.MeshBasicMaterial({ color: '#38bdf8', transparent: true, opacity: 0.86 });
  const goldArcMat = new THREE.MeshBasicMaterial({ color: '#facc15' });
  const emeraldMat = new THREE.MeshBasicMaterial({ color: '#10b981', transparent: true, opacity: 0.9 });

  // High-res felt & smooth textures
  const smoothTex = makeFeltTextures(false);
  const fuzzyTex = makeFeltTextures(true);

  const smoothBallMat = new THREE.MeshStandardMaterial({
    map: smoothTex.map,
    roughness: 0.18,
    metalness: 0.08,
  });

  const fuzzyBallMat = new THREE.MeshStandardMaterial({
    map: fuzzyTex.map,
    bumpMap: fuzzyTex.bump,
    bumpScale: 0.011,
    roughness: 0.96,
    metalness: 0.0,
  });

  const haloMat = makeFuzzHaloMaterial();

  // 1. Miniature 3D Tennis Court Deck
  const courtBase = new THREE.Mesh(new THREE.BoxGeometry(1.56, 0.08, 0.78), greenOutMat);
  courtBase.position.set(0, 0.04, 0);
  courtBase.receiveShadow = true;
  courtBase.castShadow = true;
  group.add(courtBase);

  const playSurface = new THREE.Mesh(new THREE.BoxGeometry(1.36, 0.015, 0.62), blueCourtMat);
  playSurface.position.set(0, 0.084, 0);
  playSurface.receiveShadow = true;
  group.add(playSurface);

  for (const lz of [-0.30, 0.30]) {
    const l = new THREE.Mesh(new THREE.BoxGeometry(1.38, 0.014, 0.024), lineMat);
    l.position.set(0, 0.104, lz);
    group.add(l);
  }
  for (const lx of [-0.67, 0.67, 0.0]) {
    const l = new THREE.Mesh(new THREE.BoxGeometry(0.024, 0.014, 0.62), lineMat);
    l.position.set(lx, 0.104, 0);
    group.add(l);
  }

  // Center 3D Net + Posts
  const netGroup = new THREE.Group();
  for (const nz of [-0.33, 0.33]) {
    const post = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.28, 12), postMat);
    post.position.set(0, 0.22, nz);
    post.castShadow = true;
    netGroup.add(post);
  }
  const netTop = new THREE.Mesh(new THREE.BoxGeometry(0.016, 0.026, 0.68), lineMat);
  netTop.position.set(0, 0.34, 0);
  netGroup.add(netTop);
  const netMesh = new THREE.Mesh(new THREE.BoxGeometry(0.010, 0.23, 0.65), netMat);
  netMesh.position.set(0, 0.215, 0);
  netGroup.add(netMesh);
  group.add(netGroup);

  // Build authentic smooth or fuzzy 3D tennis ball with real hourglass seam (NO spikes!)
  const makeBall = (radius: number, isFuzzy: boolean) => {
    const g = new THREE.Group();
    const sphere = new THREE.Mesh(
      new THREE.SphereGeometry(radius, 32, 24),
      isFuzzy ? fuzzyBallMat : smoothBallMat
    );
    sphere.castShadow = true;
    sphere.receiveShadow = true;
    g.add(sphere);

    // Authentic recessed/rounded white rubber hourglass seam
    const seamCurve = makeSeamCurve(radius);
    const seamGeo = new THREE.TubeGeometry(seamCurve, 128, radius * 0.048, 12, true);
    const seamMesh = new THREE.Mesh(seamGeo, seamGrooveMat);
    g.add(seamMesh);

    if (isFuzzy) {
      // Soft backlit fuzzy velvet halo shell (wisps removed to eliminate per-frame alpha flicker)
      const halo = new THREE.Mesh(new THREE.SphereGeometry(radius * 1.075, 28, 22), haloMat);
      g.add(halo);
    }
    return g;
  };

  const smoothBall = makeBall(0.118, false);
  const fuzzyBall = makeBall(0.140, true);
  group.add(smoothBall, fuzzyBall);

  // Red high-speed airflow streaks
  const redFlows = new THREE.Group();
  for (const fy of [-0.11, 0.0, 0.11]) {
    const bar = new THREE.Mesh(new THREE.BoxGeometry(0.95, 0.018, 0.020), redFlowMat);
    bar.position.set(-0.22, 0.34 + fy, 0.08);
    redFlows.add(bar);
  }
  group.add(redFlows);

  // Cyan laminar air-cushion ring hugging the fuzzy ball
  const cyanCushion = new THREE.Mesh(new THREE.TorusGeometry(0.25, 0.018, 12, 40), cyanFlowMat);
  cyanCushion.position.set(0, 0.42, 0);
  group.add(cyanCushion);

  // Emerald IN! baseline glow strip + Topspin Curve Arc
  const inZone = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.020, 0.56), emeraldMat);
  inZone.position.set(0.46, 0.10, 0);
  group.add(inZone);

  const curvePts = [
    new THREE.Vector3(-0.56, 0.28, 0),
    new THREE.Vector3(-0.18, 0.68, 0),
    new THREE.Vector3(0.24, 0.58, 0),
    new THREE.Vector3(0.48, 0.20, 0),
  ];
  const topspinArc = new THREE.Mesh(
    new THREE.TubeGeometry(new THREE.CatmullRomCurve3(curvePts), 28, 0.018, 8, false),
    goldArcMat
  );
  group.add(topspinArc);

  return {
    group,
    update: (state, p, t) => {
      netGroup.visible = true;
      smoothBall.visible = false;
      fuzzyBall.visible = false;
      redFlows.visible = false;
      cyanCushion.visible = false;
      inZone.visible = false;
      topspinArc.visible = false;

      if (state === 'smooth_fast') {
        smoothBall.visible = true;
        redFlows.visible = true;
        const bx = THREE.MathUtils.lerp(-0.55, 0.72, (p * 1.15) % 1.0);
        smoothBall.position.set(bx, 0.42 + Math.sin(p * Math.PI) * 0.18, 0);
        smoothBall.rotation.set(0.3, 0.2, -t * 10);
        redFlows.position.x = bx * 0.45 - 0.15;
      } else if (state === 'wind_tunnel') {
        netGroup.visible = false;
        smoothBall.visible = true;
        redFlows.visible = true;
        smoothBall.position.set(0, 0.40 + Math.sin(t * 6) * 0.02, 0);
        smoothBall.scale.setScalar(1.38);
        smoothBall.rotation.set(t * 2, t * 4, 0);
        redFlows.position.x = Math.sin(t * 12) * 0.18;
      } else if (state === 'fuzzy_drag') {
        netGroup.visible = false;
        fuzzyBall.visible = true;
        cyanCushion.visible = true;
        fuzzyBall.position.set(0, 0.44 + Math.sin(t * 3.0) * 0.022, 0);
        fuzzyBall.scale.setScalar(1.45);
        fuzzyBall.rotation.set(0.35, t * 1.8, -t * 1.3);
        cyanCushion.position.copy(fuzzyBall.position);
        cyanCushion.rotation.set(Math.sin(t * 2) * 0.35, t * 2.4, t * 1.4);
      } else if (state === 'topspin_curve') {
        fuzzyBall.visible = true;
        topspinArc.visible = true;
        inZone.visible = true;
        const k = Math.min(1.0, (p * 1.1) % 1.0);
        const curve = new THREE.CatmullRomCurve3(curvePts);
        const pos = curve.getPoint(k);
        fuzzyBall.position.copy(pos);
        fuzzyBall.scale.setScalar(0.95);
        fuzzyBall.rotation.set(0.3, 0.4, -t * 14);
        inZone.scale.setScalar(1.0 + 0.05 * Math.sin(t * 8));
      } else {
        fuzzyBall.visible = true;
        inZone.visible = true;
        const rx = Math.sin(t * 2.8) * 0.46;
        fuzzyBall.position.set(rx, 0.36 + Math.abs(Math.cos(t * 2.8)) * 0.28, 0);
        fuzzyBall.scale.setScalar(1.02);
        fuzzyBall.rotation.set(0.25, 0.3, -rx * 8);
      }
    },
  };
}
