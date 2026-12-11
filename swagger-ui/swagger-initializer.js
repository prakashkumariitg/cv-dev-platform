// Swagger UI setup for the local API docs at http://localhost:8081.
// Shows both contracts. "Try it out" sends requests to the server chosen in the Servers dropdown.
window.onload = function () {
  window.ui = SwaggerUIBundle({
    urls: [
      { url: "./specs/ledger-openapi.yaml", name: "Ledger API v0.1" },
      { url: "./specs/risk-openapi.yaml", name: "Risk API v0.1" },
    ],
    "urls.primaryName": "Ledger API v0.1",
    dom_id: "#swagger-ui",
    deepLinking: true,
    tryItOutEnabled: true,
    displayRequestDuration: true,
    presets: [SwaggerUIBundle.presets.apis, SwaggerUIStandalonePreset],
    plugins: [SwaggerUIBundle.plugins.DownloadUrl],
    layout: "StandaloneLayout",
    // The ledger contract uses OAuth2, but locally there is no token server. The Prism mock accepts any
    // bearer token, so add a demo token to requests sent to the mock if none was set.
    requestInterceptor: (req) => {
      if (req.url.includes("localhost:4010") && !req.headers["Authorization"]) {
        req.headers["Authorization"] = "Bearer swagger-demo-token";
      }
      return req;
    },
  });
};
