# Build from the repository root. Mount run directories at execution time.
FROM rust:1.92.0-slim-trixie@sha256:bf3368a992915f128293ac76917ab6e561e4dda883273c8f5c9f6f8ea37a378e AS build
WORKDIR /build
COPY Cargo.toml Cargo.lock ./
COPY src/ src/
COPY third_party/openwepp/ third_party/openwepp/
COPY examples/p23-day94/state.rs examples/p23-day94/p23.cli examples/p23-day94/
RUN cargo build --release --locked --bin wepp-forest-rs

FROM debian:trixie-slim@sha256:a72b4433de1cf7d6bae0c4cee74d0547f58601a643b3375f070c51600d63b6b2
COPY --from=build /build/target/release/wepp-forest-rs /usr/local/bin/
COPY LICENSE NOTICE CITATION.cff /usr/share/doc/wepp-forest-rs/
COPY docs/attribution.md /usr/share/doc/wepp-forest-rs/docs/
COPY third_party/openwepp/LICENSE third_party/openwepp/NOTICE third_party/openwepp/Apache-2.0.txt /usr/share/doc/wepp-forest-rs/third_party/openwepp/
WORKDIR /work
USER 65534:65534
ENTRYPOINT ["/usr/local/bin/wepp-forest-rs"]
