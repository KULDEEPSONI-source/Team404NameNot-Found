import React, { useEffect, useRef } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { ContactShadows, Environment, Lightformer, RoundedBox } from "@react-three/drei";
import * as THREE from "three";
import type { RobotState } from "../../types";

interface RobotProps {
  state: RobotState;
  height?: number | string;
  trackingEnabled?: boolean;
  interactiveHint?: boolean;
}

const STATE_THEMES: Record<RobotState, { eye: string; intensity: number; label: string }> = {
  idle: { eye: "#43DFFF", intensity: 0.9, label: "Standing by" },
  scanning: { eye: "#43DFFF", intensity: 1.15, label: "Scanning" },
  analysing: { eye: "#4F9BFF", intensity: 0.95, label: "Analysing" },
  vulnerability_found: { eye: "#FF8A35", intensity: 1.05, label: "Finding detected" },
  completed: { eye: "#43DFFF", intensity: 1, label: "Assessment complete" },
};

interface ToyEyeProps {
  x: number;
  color: string;
  intensity: number;
  eyeRef: React.RefObject<THREE.Group>;
  pupilRef: React.RefObject<THREE.Group>;
  lensRef: React.RefObject<THREE.MeshPhysicalMaterial>;
}

const ToyEye: React.FC<ToyEyeProps> = ({ x, color, intensity, eyeRef, pupilRef, lensRef }) => (
  <group position={[x, 0.11, 0.62]}>
    <RoundedBox args={[0.43, 0.48, 0.17]} radius={0.19} smoothness={8}>
      <meshPhysicalMaterial color="#202735" metalness={0.68} roughness={0.23} clearcoat={0.85} />
    </RoundedBox>
    <mesh position={[0, 0, 0.094]}>
      <torusGeometry args={[0.192, 0.025, 12, 48]} />
      <meshPhysicalMaterial color="#AEBBCC" metalness={0.86} roughness={0.2} clearcoat={1} />
    </mesh>
    <group ref={eyeRef} position={[0, 0, 0.012]}>
      <mesh position={[0, 0, 0.085]} scale={[0.145, 0.176, 0.073]}>
        <sphereGeometry args={[1, 32, 24]} />
        <meshPhysicalMaterial
          ref={lensRef}
          color="#C9F8FF"
          emissive={color}
          emissiveIntensity={intensity}
          metalness={0.16}
          roughness={0.12}
          clearcoat={1}
          clearcoatRoughness={0.08}
        />
      </mesh>
      <group ref={pupilRef} position={[0, 0, 0.16]}>
        <mesh scale={[0.064, 0.083, 0.025]}>
          <sphereGeometry args={[1, 24, 18]} />
          <meshPhysicalMaterial color="#12365B" metalness={0.28} roughness={0.12} clearcoat={1} />
        </mesh>
        <mesh position={[-0.022, 0.032, 0.027]} scale={[0.017, 0.018, 0.01]}>
          <sphereGeometry args={[1, 16, 12]} />
          <meshBasicMaterial color="#FFFFFF" />
        </mesh>
      </group>
    </group>
    <mesh position={[0, 0.257, 0.1]} rotation={[0, 0, x < 0 ? 0.08 : -0.08]}>
      <RoundedBox args={[0.38, 0.075, 0.09]} radius={0.035} smoothness={5}>
        <meshPhysicalMaterial color="#F3F6FC" metalness={0.38} roughness={0.22} clearcoat={0.8} />
      </RoundedBox>
    </mesh>
  </group>
);

const RobotAssembly: React.FC<{
  robotState: RobotState;
  containerRef: React.RefObject<HTMLDivElement>;
  trackingEnabled: boolean;
}> = ({ robotState, containerRef, trackingEnabled }) => {
  const rootRef = useRef<THREE.Group>(null);
  const headRef = useRef<THREE.Group>(null);
  const bodyRef = useRef<THREE.Group>(null);
  const leftArmRef = useRef<THREE.Group>(null);
  const rightArmRef = useRef<THREE.Group>(null);
  const leftLegRef = useRef<THREE.Group>(null);
  const rightLegRef = useRef<THREE.Group>(null);
  const leftEyeRef = useRef<THREE.Group>(null);
  const rightEyeRef = useRef<THREE.Group>(null);
  const leftPupilRef = useRef<THREE.Group>(null);
  const rightPupilRef = useRef<THREE.Group>(null);
  const leftLensRef = useRef<THREE.MeshPhysicalMaterial>(null);
  const rightLensRef = useRef<THREE.MeshPhysicalMaterial>(null);
  const targetPointer = useRef({ x: 0, y: 0 });
  const smoothPointer = useRef({ x: 0, y: 0 });
  const blinkRemaining = useRef(0);
  const nextBlinkAt = useRef(3.2);
  const theme = STATE_THEMES[robotState] ?? STATE_THEMES.idle;

  useEffect(() => {
    if (!trackingEnabled) {
      targetPointer.current.x = 0;
      targetPointer.current.y = 0;
      return;
    }

    const onPointerMove = (event: PointerEvent) => {
      const rect = containerRef.current?.getBoundingClientRect();
      const centerX = rect ? rect.left + rect.width / 2 : window.innerWidth / 2;
      const centerY = rect ? rect.top + rect.height / 2 : window.innerHeight / 2;
      targetPointer.current.x = THREE.MathUtils.clamp((event.clientX - centerX) / (window.innerWidth * 0.48), -1, 1);
      targetPointer.current.y = THREE.MathUtils.clamp((centerY - event.clientY) / (window.innerHeight * 0.45), -1, 1);
    };
    const onPointerLeave = () => {
      targetPointer.current.x = 0;
      targetPointer.current.y = 0;
    };

    window.addEventListener("pointermove", onPointerMove, { passive: true });
    window.addEventListener("mouseleave", onPointerLeave);
    return () => {
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("mouseleave", onPointerLeave);
    };
  }, [containerRef, trackingEnabled]);

  useFrame(({ clock }, delta) => {
    const dt = Math.min(delta, 0.05);
    const time = clock.getElapsedTime();
    const damping = 1 - Math.exp(-8.5 * dt);
    const targetX = trackingEnabled ? targetPointer.current.x : 0;
    const targetY = trackingEnabled ? targetPointer.current.y : 0;
    smoothPointer.current.x = THREE.MathUtils.lerp(smoothPointer.current.x, targetX, damping);
    smoothPointer.current.y = THREE.MathUtils.lerp(smoothPointer.current.y, targetY, damping);

    if (rootRef.current) {
      rootRef.current.position.y = -0.04 + Math.sin(time * 1.25) * 0.014;
      rootRef.current.rotation.y = Math.sin(time * 0.42) * 0.012;
    }
    if (headRef.current) {
      headRef.current.rotation.y = smoothPointer.current.x * 0.15 + Math.sin(time * 0.48) * 0.012;
      headRef.current.rotation.x = -smoothPointer.current.y * 0.075 + Math.sin(time * 0.62) * 0.008;
      headRef.current.rotation.z = -smoothPointer.current.x * 0.018;
      headRef.current.position.y = 0.7 + Math.sin(time * 0.82) * 0.012;
    }
    if (bodyRef.current) {
      bodyRef.current.rotation.y = smoothPointer.current.x * 0.025;
      bodyRef.current.rotation.z = Math.sin(time * 0.8) * 0.008;
    }
    if (leftArmRef.current) leftArmRef.current.rotation.z = 0.045 + Math.sin(time * 1.1) * 0.025;
    if (rightArmRef.current) rightArmRef.current.rotation.z = -0.045 - Math.sin(time * 1.1 + 0.7) * 0.025;
    if (leftLegRef.current) leftLegRef.current.rotation.x = Math.sin(time * 0.8) * 0.008;
    if (rightLegRef.current) rightLegRef.current.rotation.x = -Math.sin(time * 0.8) * 0.008;

    [leftPupilRef.current, rightPupilRef.current].forEach((pupil) => {
      if (!pupil) return;
      pupil.position.x = smoothPointer.current.x * 0.045;
      pupil.position.y = smoothPointer.current.y * 0.034;
    });

    if (time >= nextBlinkAt.current && blinkRemaining.current <= 0) {
      blinkRemaining.current = 0.17;
      nextBlinkAt.current = time + 3.5;
    }
    if (blinkRemaining.current > 0) {
      blinkRemaining.current = Math.max(0, blinkRemaining.current - dt);
      const progress = 1 - blinkRemaining.current / 0.17;
      const aperture = Math.max(0.055, Math.abs(progress - 0.5) * 2);
      if (leftEyeRef.current) leftEyeRef.current.scale.y = aperture;
      if (rightEyeRef.current) rightEyeRef.current.scale.y = aperture;
    } else {
      if (leftEyeRef.current) leftEyeRef.current.scale.y = THREE.MathUtils.lerp(leftEyeRef.current.scale.y, 1, damping);
      if (rightEyeRef.current) rightEyeRef.current.scale.y = THREE.MathUtils.lerp(rightEyeRef.current.scale.y, 1, damping);
    }

    const pulse = robotState === "scanning" ? 0.16 * Math.sin(time * 4) : 0.045 * Math.sin(time * 1.5);
    if (leftLensRef.current) leftLensRef.current.emissiveIntensity = theme.intensity + pulse;
    if (rightLensRef.current) rightLensRef.current.emissiveIntensity = theme.intensity + pulse;
  });

  return (
    <group ref={rootRef} scale={0.9}>
      <group ref={bodyRef} position={[0, -0.62, 0]}>
        <mesh position={[0, -0.39, 0]} scale={[0.58, 0.24, 0.39]}>
          <sphereGeometry args={[1, 40, 28]} />
          <meshPhysicalMaterial color="#AEBBCC" metalness={0.72} roughness={0.28} clearcoat={0.65} />
        </mesh>
        <RoundedBox args={[0.94, 0.84, 0.68]} radius={0.24} smoothness={8} position={[0, 0.02, 0]}>
          <meshPhysicalMaterial color="#F3F6FC" metalness={0.24} roughness={0.19} clearcoat={1} clearcoatRoughness={0.12} />
        </RoundedBox>
        <RoundedBox args={[0.69, 0.49, 0.13]} radius={0.14} smoothness={7} position={[0, 0.055, 0.35]}>
          <meshPhysicalMaterial color="#202735" metalness={0.48} roughness={0.25} clearcoat={0.9} />
        </RoundedBox>
        <RoundedBox args={[0.55, 0.35, 0.055]} radius={0.12} smoothness={7} position={[0, 0.06, 0.43]}>
          <meshPhysicalMaterial color="#245BFF" metalness={0.38} roughness={0.2} clearcoat={1} />
        </RoundedBox>
        <mesh position={[0, 0.06, 0.466]}>
          <circleGeometry args={[0.105, 40]} />
          <meshPhysicalMaterial color="#102C70" metalness={0.35} roughness={0.16} />
        </mesh>
        <mesh position={[0, 0.06, 0.477]}>
          <circleGeometry args={[0.065, 32]} />
          <meshBasicMaterial color="#43DFFF" />
        </mesh>
        <mesh position={[0, 0.06, 0.486]}>
          <circleGeometry args={[0.026, 24]} />
          <meshBasicMaterial color="#F3F6FC" />
        </mesh>
        {[-1, 1].map((side) => (
          <React.Fragment key={`chest-accent-${side}`}>
            <mesh position={[side * 0.205, 0.06, 0.465]}>
              <boxGeometry args={[0.035, 0.16, 0.018]} />
              <meshBasicMaterial color="#FF8A35" />
            </mesh>
            <mesh position={[side * 0.34, 0.22, 0.2]}>
              <sphereGeometry args={[0.026, 16, 12]} />
              <meshStandardMaterial color="#AEBBCC" metalness={0.9} roughness={0.2} />
            </mesh>
          </React.Fragment>
        ))}
        <RoundedBox args={[0.74, 0.095, 0.12]} radius={0.04} smoothness={5} position={[0, -0.34, 0.1]}>
          <meshPhysicalMaterial color="#245BFF" metalness={0.55} roughness={0.24} clearcoat={0.8} />
        </RoundedBox>
      </group>

      <group position={[0, -0.045, 0]}>
        <mesh>
          <cylinderGeometry args={[0.23, 0.23, 0.19, 32]} />
          <meshPhysicalMaterial color="#202735" metalness={0.75} roughness={0.24} />
        </mesh>
        <mesh position={[0, 0, 0.02]}>
          <torusGeometry args={[0.19, 0.025, 10, 40]} />
          <meshPhysicalMaterial color="#AEBBCC" metalness={0.88} roughness={0.18} />
        </mesh>
        <mesh position={[0, 0, 0.04]}>
          <boxGeometry args={[0.065, 0.22, 0.06]} />
          <meshBasicMaterial color="#43DFFF" />
        </mesh>
      </group>

      <group ref={headRef} position={[0, 0.7, 0]}>
        <RoundedBox args={[1.72, 1.53, 1.13]} radius={0.42} smoothness={10}>
          <meshPhysicalMaterial color="#F3F6FC" metalness={0.2} roughness={0.17} clearcoat={1} clearcoatRoughness={0.09} />
        </RoundedBox>
        <RoundedBox args={[1.43, 1.08, 0.17]} radius={0.31} smoothness={9} position={[0, -0.035, 0.52]}>
          <meshPhysicalMaterial color="#202735" metalness={0.48} roughness={0.22} clearcoat={0.95} />
        </RoundedBox>
        <RoundedBox args={[0.49, 0.2, 0.08]} radius={0.08} smoothness={6} position={[0, 0.57, 0.565]}>
          <meshPhysicalMaterial color="#245BFF" metalness={0.52} roughness={0.18} clearcoat={1} />
        </RoundedBox>
        <mesh position={[0, 0.575, 0.612]}>
          <boxGeometry args={[0.2, 0.025, 0.018]} />
          <meshBasicMaterial color="#43DFFF" />
        </mesh>
        <mesh position={[0, 0.61, 0.612]}>
          <circleGeometry args={[0.025, 24]} />
          <meshBasicMaterial color="#FF8A35" />
        </mesh>

        <ToyEye
          x={-0.36}
          color={theme.eye}
          intensity={theme.intensity}
          eyeRef={leftEyeRef}
          pupilRef={leftPupilRef}
          lensRef={leftLensRef}
        />
        <ToyEye
          x={0.36}
          color={theme.eye}
          intensity={theme.intensity}
          eyeRef={rightEyeRef}
          pupilRef={rightPupilRef}
          lensRef={rightLensRef}
        />

        <RoundedBox args={[0.16, 0.14, 0.1]} radius={0.045} smoothness={6} position={[0, -0.14, 0.66]} rotation={[0, 0, Math.PI / 4]}>
          <meshPhysicalMaterial color="#245BFF" metalness={0.56} roughness={0.16} clearcoat={1} />
        </RoundedBox>
        <mesh position={[0, -0.14, 0.72]}>
          <circleGeometry args={[0.022, 20]} />
          <meshBasicMaterial color="#43DFFF" />
        </mesh>

        <RoundedBox args={[0.43, 0.14, 0.085]} radius={0.06} smoothness={6} position={[0, -0.37, 0.64]}>
          <meshPhysicalMaterial color="#101722" metalness={0.42} roughness={0.22} clearcoat={0.9} />
        </RoundedBox>
        <RoundedBox args={[0.23, 0.026, 0.025]} radius={0.012} smoothness={4} position={[0, -0.37, 0.69]}>
          <meshBasicMaterial color="#43DFFF" />
        </RoundedBox>
        {[-1, 1].map((side) => (
          <mesh key={`mouth-pixel-${side}`} position={[side * 0.145, -0.365, 0.695]}>
            <circleGeometry args={[0.018, 16]} />
            <meshBasicMaterial color="#FF8A35" />
          </mesh>
        ))}

        {[-1, 1].map((side) => (
          <group key={`ear-${side}`} position={[side * 0.86, 0.02, 0.12]}>
            <mesh rotation={[0, 0, Math.PI / 2]}>
              <cylinderGeometry args={[0.2, 0.2, 0.22, 36]} />
              <meshPhysicalMaterial color="#245BFF" metalness={0.6} roughness={0.2} clearcoat={0.9} />
            </mesh>
            <mesh position={[0, 0, 0.13]}>
              <torusGeometry args={[0.15, 0.025, 10, 40]} />
              <meshPhysicalMaterial color="#AEBBCC" metalness={0.9} roughness={0.16} />
            </mesh>
            <mesh position={[0, 0, 0.14]}>
              <circleGeometry args={[0.112, 32]} />
              <meshPhysicalMaterial color="#202735" metalness={0.56} roughness={0.22} />
            </mesh>
            <mesh position={[0, 0, 0.151]}>
              <circleGeometry args={[0.065, 32]} />
              <meshBasicMaterial color="#43DFFF" />
            </mesh>
            <mesh position={[0, 0, 0.16]}>
              <circleGeometry args={[0.025, 24]} />
              <meshBasicMaterial color="#245BFF" />
            </mesh>
          </group>
        ))}

        {[-0.57, 0.57].map((x) => (
          <React.Fragment key={`face-fastener-${x}`}>
            <mesh position={[x, -0.39, 0.595]}>
              <cylinderGeometry args={[0.022, 0.022, 0.018, 16]} />
              <meshStandardMaterial color="#AEBBCC" metalness={0.9} roughness={0.19} />
            </mesh>
            <mesh position={[x, 0.39, 0.595]}>
              <boxGeometry args={[0.07, 0.018, 0.018]} />
              <meshBasicMaterial color="#43DFFF" />
            </mesh>
          </React.Fragment>
        ))}
      </group>

      {[{ side: -1, ref: leftArmRef }, { side: 1, ref: rightArmRef }].map(({ side, ref }) => (
        <group key={`arm-${side}`} ref={ref} position={[side * 0.57, -0.89, 0.02]}>
          <mesh position={[0, 0.1, 0]}>
            <sphereGeometry args={[0.2, 28, 20]} />
            <meshPhysicalMaterial color="#245BFF" metalness={0.5} roughness={0.2} clearcoat={1} />
          </mesh>
          <mesh position={[0, 0.1, 0.17]} scale={[0.11, 0.075, 0.035]}>
            <sphereGeometry args={[1, 24, 16]} />
            <meshBasicMaterial color="#FF8A35" />
          </mesh>
          <RoundedBox args={[0.19, 0.29, 0.21]} radius={0.085} smoothness={6} position={[0, -0.12, 0.015]}>
            <meshPhysicalMaterial color="#F3F6FC" metalness={0.24} roughness={0.19} clearcoat={0.95} />
          </RoundedBox>
          <mesh position={[0, -0.31, 0.02]}>
            <sphereGeometry args={[0.105, 24, 18]} />
            <meshPhysicalMaterial color="#202735" metalness={0.72} roughness={0.2} />
          </mesh>
          <RoundedBox args={[0.2, 0.25, 0.22]} radius={0.075} smoothness={6} position={[0, -0.48, 0.015]}>
            <meshPhysicalMaterial color="#AEBBCC" metalness={0.52} roughness={0.23} clearcoat={0.85} />
          </RoundedBox>
          <RoundedBox args={[0.13, 0.11, 0.17]} radius={0.045} smoothness={5} position={[0, -0.65, 0.04]}>
            <meshPhysicalMaterial color="#245BFF" metalness={0.48} roughness={0.2} clearcoat={0.95} />
          </RoundedBox>
        </group>
      ))}

      {[{ side: -1, ref: leftLegRef }, { side: 1, ref: rightLegRef }].map(({ side, ref }) => (
        <group key={`leg-${side}`} ref={ref} position={[side * 0.25, -1.08, 0]}>
          <mesh position={[0, 0.06, 0]}>
            <sphereGeometry args={[0.13, 24, 18]} />
            <meshPhysicalMaterial color="#202735" metalness={0.75} roughness={0.2} />
          </mesh>
          <RoundedBox args={[0.22, 0.25, 0.25]} radius={0.08} smoothness={6} position={[0, -0.09, 0]}>
            <meshPhysicalMaterial color="#245BFF" metalness={0.48} roughness={0.21} clearcoat={0.9} />
          </RoundedBox>
          <mesh position={[0, -0.25, 0.015]}>
            <sphereGeometry args={[0.115, 24, 18]} />
            <meshPhysicalMaterial color="#202735" metalness={0.76} roughness={0.2} />
          </mesh>
          <RoundedBox args={[0.21, 0.23, 0.23]} radius={0.07} smoothness={6} position={[0, -0.41, 0]}>
            <meshPhysicalMaterial color="#F3F6FC" metalness={0.28} roughness={0.19} clearcoat={0.95} />
          </RoundedBox>
          <RoundedBox args={[0.37, 0.18, 0.47]} radius={0.08} smoothness={7} position={[0, -0.59, 0.1]}>
            <meshPhysicalMaterial color="#202735" metalness={0.35} roughness={0.23} clearcoat={0.8} />
          </RoundedBox>
          <RoundedBox args={[0.22, 0.045, 0.035]} radius={0.018} smoothness={4} position={[0, -0.55, 0.34]}>
            <meshBasicMaterial color="#43DFFF" />
          </RoundedBox>
        </group>
      ))}

      <pointLight position={[0, 0.55, 1.25]} intensity={0.24} distance={2.2} color="#43DFFF" />
      <ContactShadows position={[0, -1.62, 0]} opacity={0.2} scale={3.5} blur={2.2} far={2.6} color="#202735" />
    </group>
  );
};

export const BugHunterRobot: React.FC<RobotProps> = ({
  state,
  height = 340,
  trackingEnabled = true,
  interactiveHint = false,
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const theme = STATE_THEMES[state] ?? STATE_THEMES.idle;

  return (
    <div
      ref={containerRef}
      className="relative w-full select-none"
      style={{ height, pointerEvents: "none" }}
      aria-hidden={!interactiveHint}
    >
      <div className="pointer-events-none absolute inset-x-[12%] top-[7%] h-[82%] rounded-full bg-[radial-gradient(ellipse_at_center,rgba(36,91,255,0.12)_0%,rgba(67,223,255,0.07)_38%,transparent_72%)] blur-2xl" />
      <Canvas
        className="relative z-10"
        shadows
        dpr={[1, 1.45]}
        camera={{ position: [0, 0.02, 4.25], fov: 40 }}
        gl={{ antialias: true, alpha: true, powerPreference: "low-power" }}
      >
        <ambientLight intensity={0.7} color="#E5ECF7" />
        <directionalLight position={[3.5, 4.5, 4.5]} intensity={1.75} color="#FFFFFF" castShadow />
        <directionalLight position={[-3.4, 1.2, 1.4]} intensity={1.05} color="#7899D0" />
        <spotLight position={[0, 3.6, 2.5]} intensity={1.1} angle={0.65} penumbra={0.8} color={theme.eye} />
        <Environment resolution={128} frames={1}>
          <Lightformer form="rect" intensity={2.2} color="#F3F6FC" position={[0, 4, 2]} scale={[5, 1.4, 1]} />
          <Lightformer form="rect" intensity={1.4} color="#557CC2" position={[4, 1, 1]} scale={[2, 3.5, 1]} rotation={[0, -Math.PI / 2, 0]} />
          <Lightformer form="rect" intensity={1.35} color="#B5C6E0" position={[-4, 1, 1]} scale={[2, 3.5, 1]} rotation={[0, Math.PI / 2, 0]} />
        </Environment>
        <RobotAssembly robotState={state} containerRef={containerRef} trackingEnabled={trackingEnabled} />
      </Canvas>
      {interactiveHint && (
        <div className="pointer-events-none absolute bottom-2 left-1/2 z-20 flex -translate-x-1/2 items-center gap-2 whitespace-nowrap rounded-full border border-white/10 bg-white/80 px-3.5 py-1 text-[11px] text-[#8792A8] shadow-sm backdrop-blur-md">
          <span>Cursor tracking active</span>
          <span className="text-slate-400">·</span>
          <span className="font-semibold uppercase tracking-wider" style={{ color: theme.eye }}>
            {state.replace("_", " ")}
          </span>
        </div>
      )}
    </div>
  );
};
