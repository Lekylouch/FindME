"""Structures de données et tri écrits à la main (aucune bibliothèque de calcul).

* MinHeap    : tas binaire min = file de priorité (Dijkstra, Prim)
* Queue      : file FIFO (parcours en largeur)
* UnionFind  : ensembles disjoints (Kruskal)
* merge_sort : tri fusion stable, O(n log n)
"""


class MinHeap:
    """Tas binaire min stocké dans un tableau : push / pop en O(log n)."""

    def __init__(self):
        self._a = []

    def __len__(self):
        return len(self._a)

    def push(self, priority, item):
        a = self._a
        a.append((priority, item))
        i = len(a) - 1
        while i > 0:                       # remonter (sift-up)
            parent = (i - 1) // 2
            if a[parent] <= a[i]:
                break
            a[parent], a[i] = a[i], a[parent]
            i = parent

    def pop(self):
        a = self._a
        top = a[0]
        last = a.pop()
        if a:
            a[0] = last
            i, n = 0, len(a)
            while True:                    # descendre (sift-down)
                left, right, smallest = 2 * i + 1, 2 * i + 2, i
                if left < n and a[left] < a[smallest]:
                    smallest = left
                if right < n and a[right] < a[smallest]:
                    smallest = right
                if smallest == i:
                    break
                a[i], a[smallest] = a[smallest], a[i]
                i = smallest
        return top


class Queue:
    """File FIFO : tableau + indice de tête (enfiler / défiler en O(1))."""

    def __init__(self):
        self._a = []
        self._head = 0

    def __len__(self):
        return len(self._a) - self._head

    def push(self, x):
        self._a.append(x)

    def pop(self):
        x = self._a[self._head]
        self._head += 1
        return x


class UnionFind:
    """Union-Find : compression de chemin (itérative) + union par rang."""

    def __init__(self, items):
        self.parent = {i: i for i in items}
        self.rank = {i: 0 for i in items}
        self.count = len(self.parent)

    def find(self, x):
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        self.count -= 1
        return True


def merge_sort(items, key=lambda x: x):
    """Tri fusion stable : renvoie une nouvelle liste triée."""
    n = len(items)
    if n <= 1:
        return list(items)
    left = merge_sort(items[: n // 2], key)
    right = merge_sort(items[n // 2:], key)
    out, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if key(right[j]) < key(left[i]):
            out.append(right[j]); j += 1
        else:
            out.append(left[i]); i += 1
    out.extend(left[i:])
    out.extend(right[j:])
    return out
