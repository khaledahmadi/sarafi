const PERSIAN_DIGITS = "۰۱۲۳۴۵۶۷۸۹";
const ARABIC_DIGITS = "٠١٢٣٤٥٦٧٨٩";

/** Converts Persian (۰-۹) and Arabic-Indic (٠-٩) digits to ASCII 0-9. */
export function asciiDigits(value: string): string {
  return value.replace(/[۰-۹٠-٩]/g, (digit) => {
    const persian = PERSIAN_DIGITS.indexOf(digit);
    return String(persian >= 0 ? persian : ARABIC_DIGITS.indexOf(digit));
  });
}

/**
 * Digits only, for wa.me links. Settings are rendered with locale digits
 * (fa/ps show ۰-۹), so normalize to ASCII before stripping.
 */
export function whatsappDigits(value: string): string {
  return asciiDigits(value).replace(/[^\d]/g, "");
}

export function whatsappHref(phone: string, text?: string): string | null {
  const digits = whatsappDigits(phone);
  if (digits.length < 8) return null;
  const url = new URL(`https://wa.me/${digits}`);
  const message = text?.trim();
  if (message) url.searchParams.set("text", message);
  return url.toString();
}

/** tel: link with ASCII digits (dialers don't accept ۰-۹) and no spaces. */
export function telHref(phone: string): string {
  const cleaned = asciiDigits(phone).replace(/[^\d+]/g, "");
  return `tel:${cleaned}`;
}
