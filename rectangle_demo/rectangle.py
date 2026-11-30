class Rectangle:
    def __init__(self, length: int, width: int):
        self.length: int = length
        self.width: int = width
        self._index: int = 0

    def __iter__(self):
        self._index = 0
        return self

    def __next__(self) -> dict:
        if self._index == 0:
            self._index += 1
            return {'length': self.length}
        elif self._index == 1:
            self._index += 1
            return {'width': self.width}
        raise StopIteration
