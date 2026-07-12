import * as ImagePicker from "expo-image-picker";
import { useMemo, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";

import { AvatarViewer } from "../components/AvatarViewer";
import { createAvatarJob, createGarmentJob, fileUrl } from "../lib/api";
import { useJobPolling } from "../lib/useJob";

export default function HomeScreen() {
  const [photoUri, setPhotoUri] = useState<string | null>(null);
  const [heightCm, setHeightCm] = useState("175");
  const [genderScore, setGenderScore] = useState<0 | 1>(1);
  const [avatarJobId, setAvatarJobId] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const [garmentPhotoUri, setGarmentPhotoUri] = useState<string | null>(null);
  const [garmentJobId, setGarmentJobId] = useState<string | null>(null);
  const [garmentSubmitting, setGarmentSubmitting] = useState(false);
  const [viewerError, setViewerError] = useState<string | null>(null);

  const { job: avatarJob, error: avatarError } = useJobPolling(avatarJobId);
  const { job: garmentJob, error: garmentError } = useJobPolling(garmentJobId);

  const avatarReady = avatarJob?.status === "done";

  // garment job's result (once done) takes over the display; otherwise fall
  // back to the plain avatar.
  const glbUrl = useMemo(() => {
    const garmentGlbKey =
      garmentJob?.status === "done" ? (garmentJob.result.glb_key as string | undefined) : undefined;
    const avatarGlbKey = avatarReady ? (avatarJob!.result.glb_key as string | undefined) : undefined;
    const key = garmentGlbKey ?? avatarGlbKey;
    return key ? fileUrl(key) : undefined;
  }, [avatarJob, avatarReady, garmentJob]);

  const pickPhoto = async () => {
    const permission = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!permission.granted) return;
    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      quality: 0.9,
    });
    if (!result.canceled && result.assets[0]) {
      setPhotoUri(result.assets[0].uri);
    }
  };

  const pickGarmentPhoto = async () => {
    const permission = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!permission.granted) return;
    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      quality: 0.9,
    });
    if (!result.canceled && result.assets[0]) {
      setGarmentPhotoUri(result.assets[0].uri);
    }
  };

  const submit = async () => {
    if (!photoUri) return;
    setSubmitting(true);
    try {
      const created = await createAvatarJob(photoUri, Number(heightCm), genderScore);
      setAvatarJobId(created.id);
      setGarmentJobId(null);
    } catch (err) {
      console.error(err);
    } finally {
      setSubmitting(false);
    }
  };

  const submitGarment = async () => {
    if (!garmentPhotoUri || !avatarJobId) return;
    setGarmentSubmitting(true);
    try {
      const created = await createGarmentJob(avatarJobId, garmentPhotoUri);
      setGarmentJobId(created.id);
    } catch (err) {
      console.error(err);
    } finally {
      setGarmentSubmitting(false);
    }
  };

  const isBuilding = avatarJob !== null && avatarJob.status !== "done" && avatarJob.status !== "failed";
  const isDraping = garmentJob !== null && garmentJob.status !== "done" && garmentJob.status !== "failed";

  return (
    <View style={styles.container}>
      <AvatarViewer glbUrl={glbUrl} onLoadError={setViewerError} />
      {viewerError && (
        <Text style={[styles.errorText, styles.viewerErrorBanner]}>
          GLB load error: {viewerError}
        </Text>
      )}

      <View style={styles.panel}>
        <View style={styles.row}>
          <Pressable style={styles.secondaryButton} onPress={pickPhoto}>
            <Text style={styles.buttonText}>
              {photoUri ? "Change photo" : "Pick full-body photo"}
            </Text>
          </Pressable>
        </View>

        <View style={styles.row}>
          <Text style={styles.label}>Height (cm)</Text>
          <TextInput
            style={styles.input}
            value={heightCm}
            onChangeText={setHeightCm}
            keyboardType="numeric"
          />
        </View>

        <View style={styles.row}>
          <Text style={styles.label}>Gender</Text>
          <Pressable
            style={[styles.toggleButton, genderScore === 0 && styles.toggleButtonActive]}
            onPress={() => setGenderScore(0)}
          >
            <Text style={styles.buttonText}>Female</Text>
          </Pressable>
          <Pressable
            style={[styles.toggleButton, genderScore === 1 && styles.toggleButtonActive]}
            onPress={() => setGenderScore(1)}
          >
            <Text style={styles.buttonText}>Male</Text>
          </Pressable>
        </View>

        <Pressable
          style={[styles.button, (!photoUri || submitting) && styles.buttonDisabled]}
          onPress={submit}
          disabled={!photoUri || submitting}
        >
          <Text style={styles.buttonText}>
            {submitting ? "Uploading..." : "Build my 3D avatar"}
          </Text>
        </Pressable>

        {isBuilding && (
          <View style={styles.status}>
            <ActivityIndicator />
            <Text style={styles.statusText}>{avatarJob!.status}...</Text>
          </View>
        )}
        {avatarJob?.status === "failed" && (
          <Text style={styles.errorText}>failed: {avatarJob.error}</Text>
        )}
        {avatarError && <Text style={styles.errorText}>error: {avatarError}</Text>}

        {avatarReady && (
          <>
            <View style={styles.divider} />
            <Text style={styles.sectionTitle}>Try on a garment</Text>
            <View style={styles.row}>
              <Pressable style={styles.secondaryButton} onPress={pickGarmentPhoto}>
                <Text style={styles.buttonText}>
                  {garmentPhotoUri ? "Change garment photo" : "Pick garment photo"}
                </Text>
              </Pressable>
            </View>
            <Pressable
              style={[styles.button, (!garmentPhotoUri || garmentSubmitting) && styles.buttonDisabled]}
              onPress={submitGarment}
              disabled={!garmentPhotoUri || garmentSubmitting}
            >
              <Text style={styles.buttonText}>
                {garmentSubmitting ? "Uploading..." : "Drape garment on avatar"}
              </Text>
            </Pressable>

            {isDraping && (
              <View style={styles.status}>
                <ActivityIndicator />
                <Text style={styles.statusText}>{garmentJob!.status}...</Text>
              </View>
            )}
            {garmentJob?.status === "failed" && (
              <Text style={styles.errorText}>failed: {garmentJob.error}</Text>
            )}
            {garmentError && <Text style={styles.errorText}>error: {garmentError}</Text>}
          </>
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#1a1a1a" },
  panel: { padding: 16, gap: 10 },
  row: { flexDirection: "row", alignItems: "center", gap: 10 },
  label: { color: "white", width: 80 },
  input: {
    flex: 1,
    backgroundColor: "#2a2a2a",
    color: "white",
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  button: {
    backgroundColor: "#4a6fa5",
    paddingVertical: 12,
    borderRadius: 8,
    alignItems: "center",
  },
  secondaryButton: {
    flex: 1,
    backgroundColor: "#3a3a3a",
    paddingVertical: 12,
    borderRadius: 8,
    alignItems: "center",
  },
  toggleButton: {
    paddingVertical: 8,
    paddingHorizontal: 16,
    borderRadius: 8,
    backgroundColor: "#2a2a2a",
  },
  toggleButtonActive: { backgroundColor: "#4a6fa5" },
  buttonDisabled: { opacity: 0.5 },
  buttonText: { color: "white", fontWeight: "600" },
  status: { flexDirection: "row", alignItems: "center", gap: 8 },
  statusText: { color: "white" },
  errorText: { color: "#e39e9e" },
  viewerErrorBanner: {
    position: "absolute",
    top: 8,
    left: 8,
    right: 8,
    backgroundColor: "#00000099",
    padding: 8,
    borderRadius: 6,
  },
  divider: { height: 1, backgroundColor: "#3a3a3a", marginVertical: 4 },
  sectionTitle: { color: "white", fontWeight: "700", fontSize: 16 },
});
