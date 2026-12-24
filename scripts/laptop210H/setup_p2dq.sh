#!/usr/bin/env bash
set -euo pipefail
d=~/p20/tools/p2dq_src
mkdir -p "$d"
for i in $(seq 1 200); do
  f="$d/f$i.c"
  {
    echo "#include <stdint.h>"
    echo "uint64_t fn_$i(uint64_t x) {"
    echo "  uint64_t y = x;"
    for j in $(seq 1 40); do
      echo "  y = y * 6364136223846793005ULL + $j + $i;"
    done
    echo "  return y;"
    echo "}"
  } > "$f"
done
cat > "$d/Makefile" <<'EOF'
SRCS = $(wildcard *.c)
OBJS = $(SRCS:.c=.o)

all: $(OBJS)

%.o: %.c
	gcc -O2 -c $<

clean:
	rm -f $(OBJS)
EOF
truncate -s 256M /tmp/p2dq_fiofile
echo "p2dq workload ready at $d"
