"""Тесты режима обратных зависимостей (этап 4)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from config import load_config  # noqa: E402
from graph import DependencyGraph  # noqa: E402
from repository import (  # noqa: E402
    AptRepository, TestRepository, reverse_index)

REPOS = os.path.join(ROOT, "tests", "repos")
CONFIGS = os.path.join(ROOT, "tests", "configs")
SAMPLE = os.path.join(ROOT, "tests", "data", "Packages")
NO_LIMIT = 100


def reverse_graph(repo_name, root, max_depth=NO_LIMIT, filter_substring=""):
    """Строит граф обратных зависимостей по тестовому репозиторию."""
    repo = TestRepository(os.path.join(REPOS, repo_name))
    graph = DependencyGraph(repo.get_reverse_dependencies, max_depth,
                            filter_substring)
    return graph.build(root)


class ReverseIndexTest(unittest.TestCase):
    """Переворот рёбер графа."""

    def test_reverse_index(self):
        """Рёбра «X зависит от Y» превращаются в «от Y зависит X»."""
        graph = {"A": ["B", "C"], "B": ["C"], "C": []}
        self.assertEqual(reverse_index(graph),
                         {"B": ["A"], "C": ["A", "B"]})


class RepositoryReverseTest(unittest.TestCase):
    """Метод get_reverse_dependencies у обоих репозиториев."""

    def test_test_repository(self):
        """Тестовый репозиторий: от D зависят B, C и F."""
        repo = TestRepository(os.path.join(REPOS, "reverse.txt"))
        self.assertEqual(repo.get_reverse_dependencies("D"), ["B", "C", "F"])
        self.assertEqual(repo.get_reverse_dependencies("A"), [])

    def test_apt_repository(self):
        """Индекс Ubuntu: от libc6 зависят curl и libcurl4."""
        with open(SAMPLE, encoding="utf-8") as file:
            repo = AptRepository(file.read())
        self.assertEqual(repo.get_reverse_dependencies("libc6"),
                         ["curl", "libcurl4"])
        self.assertEqual(repo.get_reverse_dependencies("libcurl4"),
                         ["curl"])
        self.assertEqual(repo.get_reverse_dependencies("curl"), [])


class ReverseGraphTest(unittest.TestCase):
    """Обход обратных зависимостей тем же алгоритмом DFS."""

    def test_transitive(self):
        """Транзитивно от D зависят B, C, F, A, G, H."""
        graph = reverse_graph("reverse.txt", "D")
        self.assertEqual(graph.edges["D"], ["B", "C", "F"])
        self.assertEqual(set(graph.edges), set("DBCFAGH"))
        self.assertNotIn("E", graph.edges)

    def test_depth(self):
        """При max_depth = 1 видны только прямые обратные зависимости."""
        graph = reverse_graph("reverse.txt", "D", max_depth=1)
        self.assertEqual(graph.truncated, {"B", "C", "F"})

    def test_filter(self):
        """Отфильтрованный пакет G и всё, что за ним, не учитываются."""
        graph = reverse_graph("reverse.txt", "D", filter_substring="G")
        self.assertEqual(graph.edges["F"], [])
        self.assertNotIn("H", graph.edges)

    def test_nobody_depends(self):
        """От корневого пакета A никто не зависит."""
        graph = reverse_graph("reverse.txt", "A")
        self.assertEqual(graph.edges, {"A": []})
        lines = graph.format_lines(reverse=True)
        self.assertIn("(от него никто не зависит)", lines[1])

    def test_cycle(self):
        """Цикл находится и в обратном направлении."""
        graph = reverse_graph("cycle.txt", "A")
        self.assertEqual(graph.cycles, [["A", "C", "B", "A"]])

    def test_format(self):
        """В обратном режиме стрелка «<-» и свой заголовок."""
        lines = reverse_graph("reverse.txt", "D").format_lines(reverse=True)
        self.assertTrue(lines[0].startswith("Обратные зависимости D"))
        self.assertEqual(lines[1], "  D <- B, C, F")


class ReverseConfigTest(unittest.TestCase):
    """Параметр reverse_mode в конфигурации."""

    def test_reverse_mode_true(self):
        """reverse_mode = true читается как True."""
        cfg = load_config(os.path.join(CONFIGS, "repo_reverse.csv"))
        self.assertIs(cfg["reverse_mode"], True)


if __name__ == "__main__":
    unittest.main()
