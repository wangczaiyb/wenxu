import test from "node:test";
import assert from "node:assert/strict";
import { resolveInternalRedirect } from "../src/router/redirect.ts";

const origin = "https://doculab.test";

test("keeps internal paths, queries and hashes", () => {
  assert.equal(resolveInternalRedirect("/charts?tab=style#preview", "/dashboard", origin), "/charts?tab=style#preview");
  assert.equal(resolveInternalRedirect("/documents", "/dashboard", origin), "/documents");
});

test("rejects external and protocol-relative destinations", () => {
  for (const value of ["https://evil.test/path", "//evil.test/path", "///evil.test/path", "javascript:alert(1)"]) {
    assert.equal(resolveInternalRedirect(value, "/dashboard", origin), "/dashboard");
  }
});

test("rejects backslashes, control characters and non-string values", () => {
  for (const value of ["/\\evil.test", "/safe\npath", "/safe\tpath", null, undefined, 42, { path: "/charts" }]) {
    assert.equal(resolveInternalRedirect(value, "/login", origin), "/login");
  }
});

test("uses the supplied fallback for empty input", () => {
  assert.equal(resolveInternalRedirect("", "/register", origin), "/register");
  assert.equal(resolveInternalRedirect(undefined, "/dashboard", origin), "/dashboard");
});
