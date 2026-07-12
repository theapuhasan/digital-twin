import { Platform } from "react-native";

// Override via `EXPO_PUBLIC_API_URL` (e.g. your laptop's LAN IP when testing
// on a physical phone, or with `expo start --tunnel`). Defaults assume the
// Android emulator, which reaches the host machine's localhost via 10.0.2.2.
const DEFAULT_API_URL = Platform.select({
  android: "http://10.0.2.2:8000",
  default: "http://localhost:8000",
});

export const API_BASE_URL = process.env.EXPO_PUBLIC_API_URL ?? DEFAULT_API_URL;

export type JobStatus = "queued" | "processing" | "done" | "failed";

export interface Job {
  id: string;
  type: string;
  status: JobStatus;
  payload: Record<string, unknown>;
  result: Record<string, unknown>;
  error: string | null;
}

export async function createEchoJob(message: string): Promise<Job> {
  const res = await fetch(`${API_BASE_URL}/jobs/echo`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message }),
  });
  if (!res.ok) throw new Error(`createEchoJob failed: ${res.status}`);
  return res.json();
}

export async function getJob(jobId: string): Promise<Job> {
  const res = await fetch(`${API_BASE_URL}/jobs/${jobId}`);
  if (!res.ok) throw new Error(`getJob failed: ${res.status}`);
  return res.json();
}

export async function createAvatarJob(
  photoUri: string,
  heightCm: number,
  genderScore: number
): Promise<Job> {
  const form = new FormData();
  form.append("photo", {
    uri: photoUri,
    name: "photo.jpg",
    type: "image/jpeg",
  } as unknown as Blob);
  form.append("height_cm", String(heightCm));
  form.append("gender_score", String(genderScore));

  const res = await fetch(`${API_BASE_URL}/avatars`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) throw new Error(`createAvatarJob failed: ${res.status}`);
  return res.json();
}

export function fileUrl(storageKey: string): string {
  return `${API_BASE_URL}/files/${storageKey}`;
}

export async function createGarmentJob(avatarJobId: string, garmentPhotoUri: string): Promise<Job> {
  const form = new FormData();
  form.append("avatar_job_id", avatarJobId);
  form.append("garment_photo", {
    uri: garmentPhotoUri,
    name: "garment.jpg",
    type: "image/jpeg",
  } as unknown as Blob);

  const res = await fetch(`${API_BASE_URL}/garments`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) throw new Error(`createGarmentJob failed: ${res.status}`);
  return res.json();
}
