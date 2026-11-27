export const RUNTIME_MODE = import.meta.env.VITE_RUNTIME_MODE || "server";
export const BROWSER_RUNTIME = RUNTIME_MODE === "browser";
export const LOCAL_PROCESSING = BROWSER_RUNTIME;
