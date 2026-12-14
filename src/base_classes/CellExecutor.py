from abc import ABC, abstractmethod

class CellExecutor(ABC):
    def __init__(self, environment):
        self.currentCell = None
        self._environment = environment
        # Cell brain reference selected by the user in the UI
        self.selectedCellBrainReference = None

    def selectCellBrainReference(self, cellBrain):
        self.selectedCellBrainReference = cellBrain

    @abstractmethod
    def _cycleCells(self):
        pass

    @abstractmethod
    def addCell(self, cell):
        pass

    @abstractmethod
    def removeCell(self, cell):
        pass
    
    @abstractmethod
    def clearCells(self):
        pass

    @abstractmethod
    def getCellCount(self):
        pass

    def getCells(self):
        """Return a shallow collection of live Cell objects for script access."""
        raise NotImplementedError(
            "{} must implement getCells() to expose live cells to scripts".format(
                type(self).__name__
            )
        )

    # function for renderers to access cell data to render. should return a list of cell data structures
    @abstractmethod
    def _listCellData(self):
        pass

    def cellsChangedManually(self):
        self._environment._cellsChangedManually()
