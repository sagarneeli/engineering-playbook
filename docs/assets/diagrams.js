// Renders `pre.diagram` blocks. The theme's own Mermaid integration is bypassed: it forces
// light text onto the pastel nodes in dark mode.
mermaid.initialize({ startOnLoad: false, theme: "default", flowchart: { useMaxWidth: false }, sequence: { useMaxWidth: false } });
let count = 0;
document$.subscribe(async () => {
  for (const pre of document.querySelectorAll("pre.diagram")) {
    // The Markdown keeps the hand-drawn directive for Excalidraw; on the web its striped fills are unreadable.
    const source = pre.textContent.replace(/^%%\{init.*?\}%%\s*/, "");
    const box = document.createElement("div");
    box.className = "diagram-box";
    try {
      const column = pre.parentElement.clientWidth;
      const render = async (text) => (await mermaid.render("diagram-" + ++count, text)).svg;
      let svg = await render(source);
      // A left-to-right flowchart much wider than the column reads better top-to-bottom.
      const width = Number(svg.match(/viewBox="\S+ \S+ (\S+)/)?.[1]);
      if (width > column * 1.15) svg = await render(source.replace(/^flowchart LR/, "flowchart TB"));
      box.innerHTML = svg;
      // Slightly-too-wide diagrams shrink (text stays legible); much wider ones scroll.
      if (Number(svg.match(/viewBox="\S+ \S+ (\S+)/)?.[1]) <= column * 1.35) box.classList.add("fit");
      pre.replaceWith(box);
    } catch (error) {
      console.error(error); // leave the source visible
    }
  }
});
