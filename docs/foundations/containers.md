# Programs, processes and containers

Read this if words like *kernel*, *process* or *image* are fuzzy.

## From a program to a process

A **program** is a file of instructions on disk. When you run it, the operating system creates a **process**: that program in memory, with its own ID, using CPU time.

The **kernel** is the core of the operating system. It is the only software allowed to touch hardware directly. A process that wants to read a file or send data asks the kernel through a **system call**.

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart TB
  A["your program, running as a process"] -->|"system call: open this file"| K["kernel"]
  K --> H["CPU, memory, disk, network card"]
```

## What a container is

Two apps on one machine can clash: different library versions, same port. A **container** is an ordinary process that the kernel shows a private view of the machine.

| Kernel feature | What it gives the process |
|---|---|
| Namespaces | Its own view of files, processes and network |
| cgroups | A cap on CPU and memory |

A **container image** is the packaged files the process starts with: your code plus its libraries. A **registry** stores images so other machines can download them. **Docker** is the common tool that builds images and starts containers.

## Container or virtual machine

A **virtual machine** pretends to be a whole computer and runs its own kernel. A container borrows the host's kernel. Containers start faster and weigh less; virtual machines separate things more strongly.

## Where data goes

A container's own file changes vanish when it is removed. A **volume** is storage kept outside the container so data survives.
