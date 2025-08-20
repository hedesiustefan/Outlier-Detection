#!/usr/bin/env python3
"""
Script for managing indexes on the Group column in SQLite databases.
Allows creating, dropping, and experimenting with indexes for performance testing.
"""

import argparse
import sqlite3
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple


class IndexManager:
    def __init__(self, db_path: str):
        """Initialize IndexManager with database path."""
        self.db_path = db_path
        if not Path(db_path).exists():
            raise FileNotFoundError(f"Database file not found: {db_path}")

    def get_connection(self) -> sqlite3.Connection:
        """Get database connection."""
        return sqlite3.connect(self.db_path)

    def get_application_tables(self) -> List[str]:
        """Get all application tables (excluding custid-to-name tables)."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE '%custid-to-name'"
            )
            return [row[0] for row in cursor.fetchall()]

    def has_group_column(self, table_name: str) -> bool:
        """Check if a table has a Group column."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute(f'PRAGMA table_info("{table_name}")')
                columns = [row[1] for row in cursor.fetchall()]
                return "Group" in columns
            except sqlite3.Error:
                return False

    def get_group_index_name(self, table_name: str) -> str:
        """Generate standardized index name for Group column."""
        return f"idx_{table_name.replace('-', '_')}_group"

    def index_exists(self, table_name: str) -> bool:
        """Check if index exists on Group column for given table."""
        index_name = self.get_group_index_name(table_name)
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT name FROM sqlite_master WHERE type='index' AND name=?",
                (index_name,),
            )
            return cursor.fetchone() is not None

    def create_index(self, table_name: str, force: bool = False) -> bool:
        """Create index on Group column for specified table."""
        if not self.has_group_column(table_name):
            print(f"Warning: Table '{table_name}' does not have a Group column")
            return False

        if self.index_exists(table_name) and not force:
            print(
                f"Index already exists for table '{table_name}'. Use --force to recreate."
            )
            return False

        index_name = self.get_group_index_name(table_name)

        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                if force and self.index_exists(table_name):
                    print(f"Dropping existing index '{index_name}'...")
                    cursor.execute(f"DROP INDEX IF EXISTS {index_name}")

                print(f"Creating index '{index_name}' on table '{table_name}'...")
                start_time = time.time()
                cursor.execute(f'CREATE INDEX {index_name} ON "{table_name}" ("Group")')
                conn.commit()
                end_time = time.time()

                print(
                    f"Index created successfully in {end_time - start_time:.2f} seconds"
                )
                return True
            except sqlite3.Error as e:
                print(f"Error creating index: {e}")
                return False

    def drop_index(self, table_name: str) -> bool:
        """Drop index on Group column for specified table."""
        if not self.index_exists(table_name):
            print(f"No index exists for table '{table_name}'")
            return False

        index_name = self.get_group_index_name(table_name)

        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                print(f"Dropping index '{index_name}'...")
                start_time = time.time()
                cursor.execute(f"DROP INDEX {index_name}")
                conn.commit()
                end_time = time.time()

                print(
                    f"Index dropped successfully in {end_time - start_time:.2f} seconds"
                )
                return True
            except sqlite3.Error as e:
                print(f"Error dropping index: {e}")
                return False

    def create_all_indexes(self, force: bool = False) -> Dict[str, bool]:
        """Create indexes on Group column for all applicable tables."""
        tables = self.get_application_tables()
        results = {}

        print(f"Creating indexes for {len(tables)} tables...")
        for table in tables:
            results[table] = self.create_index(table, force)

        return results

    def drop_all_indexes(self) -> Dict[str, bool]:
        """Drop all Group column indexes."""
        tables = self.get_application_tables()
        results = {}

        print(f"Dropping indexes for {len(tables)} tables...")
        for table in tables:
            results[table] = self.drop_index(table)

        return results

    def list_indexes(self) -> Dict[str, bool]:
        """List all Group column indexes and their status."""
        tables = self.get_application_tables()
        indexes = {}

        print("Group Column Index Status:")
        print("-" * 50)

        for table in tables:
            has_index = self.index_exists(table)
            has_group = self.has_group_column(table)
            indexes[table] = has_index

            status = "✓ Indexed" if has_index else "✗ Not Indexed"
            if not has_group:
                status += " (No Group column)"

            print(f"{table:<40} {status}")

        return indexes

    def benchmark_query(
        self, table_name: str, group_value: int = 0, iterations: int = 5
    ) -> Tuple[float, int]:
        """Benchmark query performance on Group column."""
        if not self.has_group_column(table_name):
            raise ValueError(f"Table '{table_name}' does not have a Group column")

        query = f'SELECT COUNT(*) FROM "{table_name}" WHERE "Group" = ?'

        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Warm up
            cursor.execute(query, (group_value,))
            result_count = cursor.fetchone()[0]

            # Benchmark
            times = []
            for _ in range(iterations):
                start_time = time.time()
                cursor.execute(query, (group_value,))
                cursor.fetchone()
                end_time = time.time()
                times.append(end_time - start_time)

            avg_time = sum(times) / len(times)
            return avg_time, result_count

    def compare_performance(
        self, table_name: str, group_value: int = 0, iterations: int = 5
    ) -> Dict[str, float]:
        """Compare query performance with and without index."""
        if not self.has_group_column(table_name):
            raise ValueError(f"Table '{table_name}' does not have a Group column")

        results = {}

        # Test with current state
        has_index = self.index_exists(table_name)
        current_state = "with_index" if has_index else "without_index"

        print(f"Benchmarking table '{table_name}' (currently {current_state})...")
        current_time, count = self.benchmark_query(table_name, group_value, iterations)
        results[current_state] = current_time

        # Toggle index state and test again
        if has_index:
            print("Dropping index for comparison...")
            self.drop_index(table_name)
            other_time, _ = self.benchmark_query(table_name, group_value, iterations)
            results["without_index"] = other_time
            print("Recreating index...")
            self.create_index(table_name, force=True)
        else:
            print("Creating index for comparison...")
            self.create_index(table_name, force=True)
            other_time, _ = self.benchmark_query(table_name, group_value, iterations)
            results["with_index"] = other_time
            print("Removing index to restore original state...")
            self.drop_index(table_name)

        print(
            f"\nPerformance Results for '{table_name}' (Group={group_value}, {count} matching rows):"
        )
        print(f"Without Index: {results['without_index']*1000:.3f}ms")
        print(f"With Index:    {results['with_index']*1000:.3f}ms")

        if results["without_index"] > 0:
            speedup = results["without_index"] / results["with_index"]
            print(f"Speedup:       {speedup:.2f}x")

        return results


def main():
    parser = argparse.ArgumentParser(
        description="Manage indexes on Group columns in SQLite database"
    )
    parser.add_argument(
        "--demo", action="store_true", help="Use demo database (db/demo_data.db)"
    )
    parser.add_argument(
        "--prod", action="store_true", help="Use production database (db/prod_data.db)"
    )
    parser.add_argument("--db-path", help="Path to SQLite database file")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # List command
    list_parser = subparsers.add_parser("list", help="List current index status")

    # Create command
    create_parser = subparsers.add_parser("create", help="Create index(es)")
    create_parser.add_argument(
        "--table", help="Specific table name (if not provided, creates for all tables)"
    )
    create_parser.add_argument(
        "--force", action="store_true", help="Force recreation of existing indexes"
    )

    # Drop command
    drop_parser = subparsers.add_parser("drop", help="Drop index(es)")
    drop_parser.add_argument(
        "--table", help="Specific table name (if not provided, drops all indexes)"
    )

    # Benchmark command
    bench_parser = subparsers.add_parser(
        "benchmark", help="Benchmark query performance"
    )
    bench_parser.add_argument("table", help="Table name to benchmark")
    bench_parser.add_argument(
        "--group", type=int, default=0, help="Group value to filter by (default: 0)"
    )
    bench_parser.add_argument(
        "--iterations",
        type=int,
        default=5,
        help="Number of benchmark iterations (default: 5)",
    )

    # Compare command
    compare_parser = subparsers.add_parser(
        "compare", help="Compare performance with/without index"
    )
    compare_parser.add_argument("table", help="Table name to compare")
    compare_parser.add_argument(
        "--group", type=int, default=0, help="Group value to filter by (default: 0)"
    )
    compare_parser.add_argument(
        "--iterations",
        type=int,
        default=5,
        help="Number of benchmark iterations (default: 5)",
    )

    args = parser.parse_args()

    # Handle database path shortcuts
    if args.demo:
        db_path = "db/demo_data.db"
    elif args.prod:
        db_path = "db/prod_data.db"
    elif args.db_path:
        db_path = args.db_path
    else:
        parser.error("Must specify either --db-path or use --demo/--prod flag")

    try:
        manager = IndexManager(db_path)
        print(f"Using database: {db_path}")
        print()

        if args.command == "list" or args.command is None:
            manager.list_indexes()

        elif args.command == "create":
            if args.table:
                manager.create_index(args.table, args.force)
            else:
                results = manager.create_all_indexes(args.force)
                successful = sum(1 for success in results.values() if success)
                print(f"\nCreated indexes for {successful}/{len(results)} tables")

        elif args.command == "drop":
            if args.table:
                manager.drop_index(args.table)
            else:
                results = manager.drop_all_indexes()
                successful = sum(1 for success in results.values() if success)
                print(f"\nDropped indexes for {successful}/{len(results)} tables")

        elif args.command == "benchmark":
            avg_time, count = manager.benchmark_query(
                args.table, args.group, args.iterations
            )
            index_status = "with" if manager.index_exists(args.table) else "without"
            print(
                f"Average query time ({index_status} index): {avg_time*1000:.3f}ms ({count} matching rows)"
            )

        elif args.command == "compare":
            manager.compare_performance(args.table, args.group, args.iterations)

        else:
            parser.print_help()

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
