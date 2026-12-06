import * as THREE from 'three';

export interface CustomPropRig {
  group: THREE.Group;
  update: (state: string, p: number, t: number, word: string) => void;
}

export function buildCustomProp(parent: THREE.Object3D): CustomPropRig {
  const group = new THREE.Group();
  parent.add(group);

  const railMat = new THREE.MeshStandardMaterial({ color: '#b5bec9', metalness: 0.75, roughness: 0.25 });
  const sleeperMat = new THREE.MeshStandardMaterial({ color: '#6b3e26', roughness: 0.8 });
  const wheelMat = new THREE.MeshStandardMaterial({ color: '#2b3445', metalness: 0.6, roughness: 0.35 });
  const coneMat = new THREE.MeshStandardMaterial({ color: '#e9c46a', metalness: 0.35, roughness: 0.35 });
  const trainCobalt = new THREE.MeshStandardMaterial({ color: '#1d3557', roughness: 0.45 });
  const trainTerra = new THREE.MeshStandardMaterial({ color: '#d65a31', roughness: 0.45 });
  const brassMat = new THREE.MeshStandardMaterial({ color: '#e9c46a', metalness: 0.2, roughness: 0.55 });
  const sparkMat = new THREE.MeshBasicMaterial({ color: '#ff4d2e' });
  const ringMat = new THREE.MeshBasicMaterial({ color: '#2ec4b6', transparent: true, opacity: 0.85 });

  // Track bed with wooden sleepers + twin steel rails
  const track = new THREE.Group();
  for (let i = -5; i <= 5; i++) {
    const sleeper = new THREE.Mesh(new THREE.BoxGeometry(0.66, 0.025, 0.055), sleeperMat);
    sleeper.position.set(0, 0.0125, i * 0.11);
    sleeper.castShadow = true;
    sleeper.receiveShadow = true;
    track.add(sleeper);
  }
  const railL = new THREE.Mesh(new THREE.BoxGeometry(0.036, 0.045, 1.2), railMat);
  railL.position.set(-0.21, 0.04, 0);
  railL.castShadow = true;
  railL.receiveShadow = true;
  const railR = railL.clone();
  railR.position.x = 0.21;
  track.add(railL, railR);
  group.add(track);

  // Train carriage + front & rear wheelsets
  const trainGroup = new THREE.Group();
  trainGroup.position.set(0, 0.155, 0);
  group.add(trainGroup);

  const makeWheelPair = (zPos: number, isCone: boolean) => {
    const pair = new THREE.Group();
    pair.position.set(0, 0, zPos);

    const axle = new THREE.Mesh(new THREE.CylinderGeometry(0.016, 0.016, 0.5, 12), wheelMat);
    axle.rotation.z = Math.PI / 2;
    axle.castShadow = true;
    pair.add(axle);

    const wheelGeom = isCone
      ? new THREE.CylinderGeometry(0.068, 0.128, 0.085, 28)
      : new THREE.CylinderGeometry(0.098, 0.098, 0.085, 28);
    const flangeGeom = new THREE.CylinderGeometry(0.145, 0.145, 0.018, 28);
    const mat = isCone ? coneMat : wheelMat;

    const buildSideWheel = (side: -1 | 1) => {
      const pivot = new THREE.Group();
      pivot.position.set(side * 0.21, 0, 0);
      const wheel = new THREE.Mesh(wheelGeom, mat);
      // Cylinder +Y points outward for side=-1 (rot +PI/2 -> -X) and outward for side=+1 (rot -PI/2 -> +X)
      wheel.rotation.z = side === -1 ? Math.PI / 2 : -Math.PI / 2;
      wheel.castShadow = true;
      pivot.add(wheel);

      const flange = new THREE.Mesh(flangeGeom, wheelMat);
      flange.rotation.z = Math.PI / 2;
      flange.position.set(-side * 0.048, 0, 0);
      flange.castShadow = true;
      pivot.add(flange);

      pair.add(pivot);
      return pivot;
    };

    const leftPivot = buildSideWheel(-1);
    const rightPivot = buildSideWheel(1);
    return { pair, leftPivot, rightPivot };
  };

  const cylFront = makeWheelPair(0.18, false);
  const cylRear = makeWheelPair(-0.18, false);
  const coneFront = makeWheelPair(0.18, true);
  const coneRear = makeWheelPair(-0.18, true);
  trainGroup.add(cylFront.pair, cylRear.pair, coneFront.pair, coneRear.pair);

  // Miniature cartoon steam locomotive chassis
  const loco = new THREE.Group();
  const chassis = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.05, 0.56), trainTerra);
  chassis.position.set(0, 0.09, 0);
  chassis.castShadow = true;
  loco.add(chassis);

  const boiler = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.13, 0.34, 20), trainCobalt);
  boiler.rotation.x = Math.PI / 2;
  boiler.position.set(0, 0.23, 0.08);
  boiler.castShadow = true;
  loco.add(boiler);

  const cab = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.28, 0.2), trainCobalt);
  cab.position.set(0, 0.25, -0.17);
  cab.castShadow = true;
  loco.add(cab);

  const cabRoof = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.035, 0.24), brassMat);
  cabRoof.position.set(0, 0.4, -0.17);
  cabRoof.castShadow = true;
  loco.add(cabRoof);

  const stack = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.038, 0.14, 16), trainTerra);
  stack.position.set(0, 0.38, 0.18);
  stack.castShadow = true;
  loco.add(stack);

  const cowcatcher = new THREE.Mesh(new THREE.ConeGeometry(0.16, 0.14, 4), brassMat);
  cowcatcher.rotation.y = Math.PI / 4;
  cowcatcher.rotation.x = Math.PI / 2;
  cowcatcher.position.set(0, 0.09, 0.32);
  cowcatcher.castShadow = true;
  loco.add(cowcatcher);
  trainGroup.add(loco);

  // Friction spark / contact highlights
  const spark = new THREE.Mesh(new THREE.SphereGeometry(0.045, 12, 10), sparkMat);
  spark.position.set(0.165, 0.05, 0.18);
  spark.visible = false;
  trainGroup.add(spark);

  const contactRing = new THREE.Mesh(new THREE.TorusGeometry(0.125, 0.012, 10, 28), ringMat);
  contactRing.rotation.y = Math.PI / 2;
  contactRing.position.set(0.21, 0, 0.18);
  contactRing.visible = false;
  trainGroup.add(contactRing);

  const setMode = (useCones: boolean) => {
    cylFront.pair.visible = !useCones;
    cylRear.pair.visible = !useCones;
    coneFront.pair.visible = useCones;
    coneRear.pair.visible = useCones;
  };

  return {
    group,
    update: (state, p, t) => {
      trainGroup.position.set(0, 0.155, 0);
      trainGroup.rotation.set(0, 0, 0);
      loco.visible = true;
      spark.visible = false;
      contactRing.visible = false;

      const useCones =
        state === 'cone_reveal' ||
        state === 'cone_shift' ||
        state === 'radius_diff' ||
        state === 'smooth_curve' ||
        state === 'final_train';
      setMode(useCones);

      let spinSpeed = 10;
      if (state === 'speeding_train') {
        trainGroup.position.z = Math.sin(t * 9) * 0.08;
        trainGroup.rotation.z = Math.sin(t * 7) * 0.03;
      } else if (state === 'flange_detail' || state === 'cylinder_wheel') {
        loco.visible = state === 'cylinder_wheel';
        trainGroup.position.x = 0.035;
      } else if (state === 'flange_grind') {
        loco.visible = false;
        trainGroup.position.x = 0.04 + Math.sin(t * 75) * 0.008;
        spark.visible = Math.sin(t * 45) > -0.2;
        spark.scale.setScalar(0.8 + 0.5 * Math.abs(Math.sin(t * 50)));
      } else if (state === 'cylinder_derail') {
        const jump = Math.min(1, p * 1.15);
        trainGroup.position.x = jump * 0.34;
        trainGroup.position.y = 0.155 + Math.sin(jump * Math.PI) * 0.16;
        trainGroup.rotation.z = -jump * 0.55;
        trainGroup.rotation.y = jump * 0.25;
        spark.visible = p < 0.45;
      } else if (state === 'cone_reveal') {
        loco.visible = false;
        spinSpeed = 4;
      } else if (state === 'cone_shift' || state === 'radius_diff') {
        loco.visible = false;
        const shift = state === 'radius_diff' ? 0.055 : Math.sin(p * Math.PI * 2) * 0.065;
        trainGroup.position.x = shift;
        contactRing.visible = state === 'radius_diff';
        contactRing.position.set(0.21, 0, 0.18);
        contactRing.scale.setScalar(1 + 0.12 * Math.sin(t * 8));
      } else if (state === 'smooth_curve' || state === 'final_train') {
        trainGroup.position.x = Math.sin(t * 3.5) * 0.04;
        trainGroup.rotation.y = Math.cos(t * 3.5) * 0.06;
      }

      const ang = t * spinSpeed;
      for (const pair of [cylFront, cylRear, coneFront, coneRear]) {
        pair.leftPivot.rotation.x = ang;
        pair.rightPivot.rotation.x = ang;
      }
    },
  };
}
