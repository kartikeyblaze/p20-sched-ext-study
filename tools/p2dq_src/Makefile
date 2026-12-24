SRCS = $(wildcard *.c)
OBJS = $(SRCS:.c=.o)

all: $(OBJS)

%.o: %.c
	gcc -O2 -c $<

clean:
	rm -f $(OBJS)
