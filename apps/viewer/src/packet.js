export function isUrl(value) {
  return /^https?:\/\//i.test(value) || value.startsWith("/@fs/") || value.startsWith("/__bodypaint_file");
}

export function isWindowsPath(value) {
  return /^[a-zA-Z]:[\\/]/.test(value);
}

export function toFetchUrl(value) {
  if (!value) return "";
  if (isUrl(value)) return value;
  if (isWindowsPath(value)) {
    return `/__bodypaint_file?path=${encodeURIComponent(value)}`;
  }
  if (value.startsWith("/")) {
    return `/__bodypaint_file?path=${encodeURIComponent(value)}`;
  }
  return value.replaceAll("\\", "/");
}

export function dirname(fetchUrl) {
  if (fetchUrl.startsWith("/__bodypaint_file")) {
    const url = new URL(fetchUrl, window.location.origin);
    const filePath = url.searchParams.get("path") ?? "";
    return filePath.replace(/[\\/][^\\/]*$/, "");
  }
  return fetchUrl.replace(/\/[^/]*$/, "");
}

export function resolveRelative(baseFetchUrl, value) {
  if (!value) return "";
  if (isUrl(value) || isWindowsPath(value) || value.startsWith("/")) return toFetchUrl(value);
  const base = dirname(baseFetchUrl);
  if (isWindowsPath(base) || base.startsWith("/")) {
    return toFetchUrl(`${base}\\${value}`);
  }
  return `${base}/${value}`.replaceAll("\\", "/");
}

export async function loadJson(value) {
  const response = await fetch(toFetchUrl(value));
  if (!response.ok) {
    throw new Error(`Unable to load JSON: ${value}`);
  }
  return response.json();
}

export function firstPacket(registry) {
  const packets = registry?.packets ?? [];
  return packets.length > 0 ? packets[0] : null;
}

