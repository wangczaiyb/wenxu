export function downloadBlob(blob: Blob, fileName: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = fileName;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}

export function safeFileName(value: string, fallback = "wenxu-output") {
  return value.replace(/[\\/:*?"<>|]/g, "_").trim() || fallback;
}

export function downloadText(text: string, fileName: string, type = "text/plain;charset=utf-8") {
  downloadBlob(new Blob([text], { type }), fileName);
}
