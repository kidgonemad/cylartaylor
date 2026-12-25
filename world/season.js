// Christmas in the place: December and New Year's Day.
const now = new Date(), asked = new URLSearchParams(globalThis.location?.search).get("xmas"); // (lookdev: ?xmas=1 or 0)
export const XMAS = asked ? asked === "1" : now.getMonth() === 11 || (now.getMonth() === 0 && now.getDate() === 1);
