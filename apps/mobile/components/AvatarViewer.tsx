import { OrbitControls, useGLTF } from "@react-three/drei/native";
import { Canvas } from "@react-three/fiber/native";
import { Component, ReactNode, Suspense } from "react";
import { StyleSheet, Text, View } from "react-native";

/**
 * Phase 0 placeholder: proves the r3f/native + expo-gl + OrbitControls path
 * works on-device. Shown until a real GLB avatar (Phase 1) is available.
 */
function PlaceholderFigure() {
  return (
    <group>
      <mesh position={[0, 0.9, 0]}>
        <sphereGeometry args={[0.35, 32, 32]} />
        <meshStandardMaterial color="#e0b090" />
      </mesh>
      <mesh position={[0, -0.1, 0]}>
        <capsuleGeometry args={[0.45, 1.2, 8, 16]} />
        <meshStandardMaterial color="#4a6fa5" />
      </mesh>
    </group>
  );
}

function GltfAvatar({ url }: { url: string }) {
  const { scene } = useGLTF(url);
  return <primitive object={scene} />;
}

class GltfErrorBoundary extends Component<
  { children: ReactNode; onError: (message: string) => void },
  { hasError: boolean }
> {
  state = { hasError: false };
  static getDerivedStateFromError() {
    return { hasError: true };
  }
  componentDidCatch(error: Error) {
    this.props.onError(error.message ?? String(error));
  }
  render() {
    if (this.state.hasError) return <PlaceholderFigure />;
    return this.props.children;
  }
}

export function AvatarViewer({
  glbUrl,
  onLoadError,
}: {
  glbUrl?: string;
  onLoadError?: (message: string) => void;
}) {
  return (
    <View style={styles.container}>
      <Canvas camera={{ position: [0, 0.8, 3], fov: 50 }}>
        <ambientLight intensity={0.6} />
        <directionalLight position={[2, 3, 2]} intensity={1} />
        <GltfErrorBoundary onError={(msg) => onLoadError?.(msg)}>
          <Suspense fallback={<PlaceholderFigure />}>
            {glbUrl ? <GltfAvatar url={glbUrl} /> : <PlaceholderFigure />}
          </Suspense>
        </GltfErrorBoundary>
        <OrbitControls enablePan={false} minDistance={1.5} maxDistance={5} />
      </Canvas>
      {glbUrl && (
        <View style={styles.debugBar} pointerEvents="none">
          <Text style={styles.debugText} numberOfLines={1}>
            {glbUrl}
          </Text>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#1a1a1a",
  },
  debugBar: {
    position: "absolute",
    bottom: 4,
    left: 4,
    right: 4,
    backgroundColor: "#00000099",
    padding: 4,
    borderRadius: 4,
  },
  debugText: {
    color: "#8f8",
    fontSize: 10,
  },
});
