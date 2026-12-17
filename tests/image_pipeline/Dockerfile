FROM alpine:3.25.0@sha256:69447917796609cfd4bc55d0e4989e311549510ca3c5ee4eb768e25dce5f78bc

RUN apk add --no-cache openjdk21-jre-headless && \
    printf 'root:x:0:0:root:/root:/sbin/nologin\nnobody:x:65534:65534:nobody:/:/sbin/nologin\n' > /etc/passwd && \
    chmod 755 /etc/ssl/certs && \
    chmod 666 /etc/ssl/certs/java/cacerts

ENV JAVA_HOME=/usr/lib/jvm/java-21-openjdk
LABEL org.opencontainers.image.source="https://example.com/example/image" \
      org.opencontainers.image.revision="0123456789abcdef0123456789abcdef01234567"
USER 65534
