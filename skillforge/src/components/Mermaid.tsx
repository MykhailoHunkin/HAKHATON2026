"use client";

import { useEffect, useId, useState } from "react";

let initialized = false;

export default function Mermaid({ chart }: { chart: string }) {
  const rawId = useId();
  const id = `m${rawId.replace(/[^a-zA-Z0-9]/g, "")}`;
  const [svg, setSvg] = useState<string>("");
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const mermaid = (await import("mermaid")).default;
        if (!initialized) {
          mermaid.initialize({
            startOnLoad: false,
            securityLevel: "strict",
            theme: "base",
            fontFamily: "inherit",
            themeVariables: {
              background: "#151922",
              primaryColor: "#1f2536",
              primaryBorderColor: "#ff7a1a",
              primaryTextColor: "#e9ecf3",
              lineColor: "#ffb347",
              secondaryColor: "#1b2030",
              tertiaryColor: "#1b2030",
              edgeLabelBackground: "#151922",
              fontSize: "15px",
            },
            flowchart: { curve: "basis", padding: 14, htmlLabels: true },
          });
          initialized = true;
        }
        const { svg } = await mermaid.render(id, chart);
        if (!cancelled) {
          setSvg(svg);
          setFailed(false);
        }
      } catch {
        if (!cancelled) setFailed(true);
        document.getElementById(`d${id}`)?.remove();
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [chart, id]);

  if (failed) {
    return (
      <pre className="overflow-x-auto rounded-xl bg-bg-2 p-4 font-mono text-xs text-muted">{chart}</pre>
    );
  }
  if (!svg) return <div className="skeleton h-48 w-full" />;
  return <div className="mermaid-wrap flex justify-center" dangerouslySetInnerHTML={{ __html: svg }} />;
}
