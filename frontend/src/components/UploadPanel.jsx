import { useRef, useState } from "react";
import { uploadFile, uploadText } from "../api";

export default function UploadPanel({ onProcessed }) {
  const [mode, setMode] = useState("file"); // "file" | "text"
  const [text, setText] = useState("");
  const [title, setTitle] = useState("");
  const [dragging, setDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const fileInputRef = useRef(null);

  async function handleFile(file) {
    if (!file) return;
    setLoading(true);
    setError(null);
    try {
      const doc = await uploadFile(file, title);
      onProcessed(doc);
      setTitle("");
    } catch (err) {
      setError(err?.response?.data?.detail || "Upload failed. Is the backend running?");
    } finally {
      setLoading(false);
    }
  }

  async function handleTextSubmit(e) {
    e.preventDefault();
    if (!text.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const doc = await uploadText(text, title);
      onProcessed(doc);
      setText("");
      setTitle("");
    } catch (err) {
      setError(err?.response?.data?.detail || "Analysis failed. Is the backend running?");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6">
      <div className="mb-4 flex gap-2">
        <button
          onClick={() => setMode("file")}
          className={`rounded-lg px-3 py-1.5 text-sm font-medium transition ${
            mode === "file" ? "bg-indigo-600 text-white" : "bg-slate-800 text-slate-300 hover:bg-slate-700"
          }`}
        >
          Upload file
        </button>
        <button
          onClick={() => setMode("text")}
          className={`rounded-lg px-3 py-1.5 text-sm font-medium transition ${
            mode === "text" ? "bg-indigo-600 text-white" : "bg-slate-800 text-slate-300 hover:bg-slate-700"
          }`}
        >
          Paste text
        </button>
      </div>

      <input
        type="text"
        placeholder="Optional title (e.g. 'DHS Cloud Migration RFP')"
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        className="mb-4 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm placeholder:text-slate-500 focus:border-indigo-500 focus:outline-none"
      />

      {mode === "file" ? (
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragging(false);
            handleFile(e.dataTransfer.files?.[0]);
          }}
          onClick={() => fileInputRef.current?.click()}
          className={`flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed p-10 text-center transition ${
            dragging ? "border-indigo-500 bg-indigo-500/5" : "border-slate-700 hover:border-slate-600"
          }`}
        >
          <p className="text-sm text-slate-300">
            Drag & drop an RFP (.pdf or .txt) here, or <span className="text-indigo-400 underline">browse</span>
          </p>
          <p className="mt-1 text-xs text-slate-500">Max ~200k characters analyzed per document</p>
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.txt,.md"
            className="hidden"
            onChange={(e) => handleFile(e.target.files?.[0])}
          />
        </div>
      ) : (
        <form onSubmit={handleTextSubmit} className="flex flex-col gap-3">
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            rows={10}
            placeholder="Paste the RFP / project requirements text here..."
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm placeholder:text-slate-500 focus:border-indigo-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={loading || !text.trim()}
            className="self-start rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? "Analyzing..." : "Analyze RFP"}
          </button>
        </form>
      )}

      {loading && mode === "file" && (
        <p className="mt-3 text-sm text-indigo-400">Analyzing document...</p>
      )}
      {error && <p className="mt-3 text-sm text-red-400">{error}</p>}
    </div>
  );
}
