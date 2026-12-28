const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { test } = require("node:test");

const template = readFileSync(join(__dirname, "../viewer-request.js"), "utf8");
const handler = new Function(`${template.replaceAll("${domain}", "example.com")}; return handler;`)();

test("visitors of www are sent to the same page of the domain", () => {
  // Given
  const request = {
    uri: "/about.html",
    headers: { host: { value: "www.example.com" } },
    rawQueryString: () => "ref=ad",
  };

  // When
  const response = handler({ request });

  // Then
  assert.equal(response.statusCode, 301);
  assert.equal(response.headers.location.value, "https://example.com/about.html?ref=ad");
});

test("visitors of a directory see its index page", () => {
  // Given
  const request = {
    uri: "/brasil/",
    headers: { host: { value: "example.com" } },
    rawQueryString: () => "",
  };

  // When
  const response = handler({ request });

  // Then
  assert.equal(response.uri, "/brasil/index.html");
});

test("visitors who leave out the last slash of a directory are sent to it", () => {
  // Given
  const request = {
    uri: "/brasil",
    headers: { host: { value: "example.com" } },
    rawQueryString: () => "",
  };

  // When
  const response = handler({ request });

  // Then
  assert.equal(response.statusCode, 301);
  assert.equal(response.headers.location.value, "https://example.com/brasil/");
});

test("visitors of a file receive it", () => {
  // Given
  const request = {
    uri: "/images/logo.svg",
    headers: { host: { value: "example.com" } },
    rawQueryString: () => "",
  };

  // When
  const response = handler({ request });

  // Then
  assert.equal(response.uri, "/images/logo.svg");
});
