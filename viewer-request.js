function handler(event) {
  const request = event.request;
  const isWww = request.headers.host.value === "www.${domain}";
  const lacksSlash = !request.uri.split("/").pop().includes(".") && !request.uri.endsWith("/");
  if (isWww || lacksSlash) {
    const query = request.rawQueryString();
    const location = "https://${domain}" + request.uri + (lacksSlash ? "/" : "") + (query ? "?" + query : "");
    return {
      statusCode: 301,
      statusDescription: "Moved Permanently",
      headers: { location: { value: location } },
    };
  }
  if (request.uri.endsWith("/")) {
    request.uri += "index.html";
  }
  return request;
}
