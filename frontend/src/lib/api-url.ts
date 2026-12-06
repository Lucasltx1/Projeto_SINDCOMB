const configuredApiUrl = process.env.NEXT_PUBLIC_API_URL?.trim();

export function getApiBaseUrl(): string {
  if (configuredApiUrl) {
    return configuredApiUrl.replace(/\/+$/, "");
  }

  if (typeof window !== "undefined") {
    return `${window.location.protocol}//${window.location.hostname}:8000`;
  }

  return "http://localhost:8000";
}
