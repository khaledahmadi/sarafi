import assert from "node:assert/strict";
import { test } from "node:test";
import { telHref, whatsappDigits, whatsappHref } from "./whatsapp.ts";

test("whatsappDigits keeps only numbers", () => {
  assert.equal(whatsappDigits("+93 70 000 0000"), "93700000000");
});

test("whatsappHref builds a wa.me link with optional text", () => {
  const href = whatsappHref("+93700000000", "سلام");
  assert.ok(href?.startsWith("https://wa.me/93700000000"));
  assert.ok(href?.includes("text="));
});

test("whatsappHref rejects a short number", () => {
  assert.equal(whatsappHref("123"), null);
});

test("whatsappDigits normalizes Persian and Arabic digits (fa/ps locales)", () => {
  assert.equal(whatsappDigits("+۹۳۷۰۰۰۰۰۰۰۰"), "93700000000");
  assert.equal(whatsappDigits("+٩٣ ٧٠ ٠٠٠ ٠٠٠٠"), "93700000000");
});

test("whatsappHref works with Persian digits", () => {
  assert.equal(whatsappHref("+۹۳۷۰۰۰۰۰۰۰۰"), "https://wa.me/93700000000");
});

test("telHref uses ASCII digits without spaces", () => {
  assert.equal(telHref("+۹۳ ۷۰ ۰۰۰ ۰۰۰۰"), "tel:+93700000000");
  assert.equal(telHref("+93 70 000 0000"), "tel:+93700000000");
});
