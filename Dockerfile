FROM rust:1-bookworm AS builder
WORKDIR /app
COPY server ./server
RUN cd server && cargo build --release

FROM debian:bookworm-slim
WORKDIR /app
COPY --from=builder /app/server/target/release/yuanlink-server .
ENV YUANLINK_STORE=/data/yuancheng-server.json
VOLUME ["/data"]
EXPOSE 21116
ENTRYPOINT ["./yuanlink-server"]
