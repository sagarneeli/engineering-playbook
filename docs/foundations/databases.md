# Databases from zero

A **database** is a program that stores data and answers questions about it safely, even when many users act at once or the power fails.

| Term | Plain meaning |
|---|---|
| Table, row, column | A grid: one row per thing, one column per property |
| SQL | The language used to ask for and change data |
| Primary key | The column that uniquely names a row |
| Index | A sorted copy of a column that makes lookups fast |
| Transaction | Several changes that all happen or none do |
| Commit | The moment a transaction becomes permanent |
| Write-ahead log (WAL) | Every change is written to a log first, so it can be replayed after a crash |
| Connection | An open session between your app and the database |
| Replica | A live copy, usually used for reads |
| Shard | One slice of the data on its own server |
| Backup | A copy saved at a point in time |

```mermaid
%%{init: {'look': 'handDrawn'}}%%
flowchart LR
  A["app"] -->|"① SQL over a connection"| D["database"]
  D -->|"② write the change to the log"| W["write-ahead log"]
  D -->|"③ later, update table files"| T["tables and indexes"]
```
