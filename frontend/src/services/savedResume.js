
async function readResponse(response) {
  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : "Unable to access your saved resume."
    );
  }

  return data;
}

export async function saveSavedResume(file, analysis) {
  const form = new FormData();

  form.append("resume", file);
  form.append("analysis", JSON.stringify(analysis));

  const response = await fetch("/api/account/resume", {
    method: "PUT",
    body: form,
    credentials: "same-origin",
    headers: {
      "X-Searchly-Request": "1",
    },
  });

  const data = await readResponse(response);

  const entry = {
    file,
    filename: data.filename,
    analysis,
    savedAt: Number(data.savedAt),
  };

  window.dispatchEvent(
    new Event("searchly:resume-changed")
  );

  return entry;
}

export async function loadSavedResume() {
  const response = await fetch("/api/account/resume", {
    credentials: "same-origin",
    cache: "no-store",
  });

  const data = await readResponse(response);

  if (!data.resume) {
    return null;
  }

  const saved = data.resume;

  const decoded = atob(saved.content);

  const bytes = Uint8Array.from(
    decoded,
    (character) => character.charCodeAt(0)
  );

  const file = new File(
    [bytes],
    saved.filename,
    {
      type: saved.mime_type,
      lastModified: Number(saved.savedAt),
    }
  );

  return {
    file,
    filename: saved.filename,
    analysis: saved.analysis,
    savedAt: Number(saved.savedAt),
  };
}

export async function removeSavedResume() {
  const response = await fetch("/api/account/resume", {
    method: "DELETE",
    credentials: "same-origin",
    headers: {
      "X-Searchly-Request": "1",
    },
  });

  await readResponse(response);

  // searchly-career-cache-cleanup
  // Do not let a cache error undo or hide a successful resume deletion.
  try {
    await fetch("/api/career/cache", {
      method: "DELETE",
      credentials: "same-origin",
      headers: {"X-Searchly-Request": "1"},
    });
  } catch {
    // The cached entry cannot be reused without the original profile.
  }


  window.dispatchEvent(
    new Event("searchly:resume-changed")
  );
}
