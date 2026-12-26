FROM debian:bookworm-slim AS b
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends gcc make libc6-dev curl ca-certificates >/dev/null
RUN curl -fsSL https://www.python.org/ftp/python/2.2.3/Python-2.2.3.tgz | tar xz -C /tmp
COPY b.sh /b.sh
RUN sh /b.sh
FROM debian:bookworm-slim
COPY --from=b /py /py
ENV PYTHONHOME=/py PYTHONPATH=/py/Lib PYTHONDONTWRITEBYTECODE=1
