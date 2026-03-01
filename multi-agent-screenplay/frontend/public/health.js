export async function healthCheck(url) {
  try {
    const res = await fetch(url);
    return res.ok;
  } catch {
    return false;
  }
}
