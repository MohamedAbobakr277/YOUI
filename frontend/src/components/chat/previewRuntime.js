// Runs inside the canvas iframe, using the same runtime bundles as the build reviewer.
(() => {
  const { path, source, config, css } = JSON.parse(document.querySelector("#preview-data").textContent);
  const root = document.querySelector("#root");
  function showError(error) {
    const message = document.createElement("pre");
    message.style.cssText = "padding:16px;white-space:pre-wrap;color:#a01616";
    message.textContent = `Preview error in ${path}\n${error?.message || error}`;
    root.replaceChildren(message);
  }
  window.addEventListener("error", event => showError(event.error || event.message));
  try {
    for (const name of ["React", "ReactDOM", "Babel", "tailwind"]) {
      if (!window[name]) throw new Error(`Could not load ${name}. Check the backend and install the review assets.`);
    }
    if (config) tailwind.config = JSON.parse(config.trim().replace(/^export\s+default\s+/, "").replace(/;$/, ""));
    const style = document.createElement("style");
    style.textContent = css;
    document.head.appendChild(style);

    const { code } = Babel.transform(source, {
      filename: path,
      presets: path.endsWith(".tsx") ? ["react", "typescript"] : ["react"],
      plugins: ["transform-modules-commonjs"],
    });
    const exports = {};
    new Function("exports", "require", code)(exports, id => {
      if (id === "react") return React;
      throw new Error(`Unsupported preview import: ${id}`);
    });
    if (!exports.default) throw new Error("The page needs a default React component export.");
    ReactDOM.flushSync(() => ReactDOM.createRoot(root).render(React.createElement(exports.default)));
  } catch (error) {
    showError(error);
  }
})();
