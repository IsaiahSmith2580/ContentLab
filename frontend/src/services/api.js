const API_BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:5000";

// Text analysis
export async function analyzeText(text) {
  const response = await fetch(`${API_BASE}/analyze`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ text }),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => null);
    throw new Error(errorData?.error || `Server error (${response.status})`);
  }

  return response.json();
}

// File analysis
export async function analyzeFile(file) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE}/upload`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => null);
    throw new Error(errorData?.error || `Server error (${response.status})`);
  }

  return response.json();
}
