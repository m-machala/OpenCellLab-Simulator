from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QListWidget, QTextEdit, QToolBar,
    QMainWindow, QCheckBox, QScrollArea, QRadioButton, 
    QButtonGroup, QSlider, QSpinBox, QSizePolicy,
    QListWidgetItem, QTreeWidget, QTreeWidgetItem, QSpacerItem, QStatusBar, QFrame,
    QDialog, QMessageBox, QToolButton, QGroupBox
)
from PyQt6.QtCore import Qt, QTimer, QSize, pyqtSignal, QUrl
from PyQt6.QtGui import QAction, QActionGroup, QIcon, QKeyEvent, QPixmap, QImage, QMouseEvent, QFont
import html
import ModuleFinder
import os
import sys
from ExportFunctions import ExportFunction, ControlElement
from base_classes.CellExecutor import CellExecutor
from base_classes.Cell import Cell
from SimulationSession import SimulationSession

class WelcomeScreen(QMainWindow):
    def __init__(self):
        super().__init__()

        centralWidget = QWidget(self)
        self.setCentralWidget(centralWidget)
        mainLayout = QVBoxLayout(centralWidget)

        self.selectedEnvironment = None
        self.selectedRenderer = None
        self.selectedExecutor = None
        self.selectedCells = []

        # introduction
        self.welcomeLabel = QLabel("Welcome to OCL!")
        mainLayout.addWidget(self.welcomeLabel)

        infoLabel = QLabel("To begin, please select an environment from the list below.")
        mainLayout.addWidget(infoLabel)

        selectionLayout = QHBoxLayout()
        mainLayout.addLayout(selectionLayout)

        # list of modules
        moduleListLayout = QVBoxLayout()
        selectionLayout.addLayout(moduleListLayout)

        moduleLabel = QLabel("Available modules:")
        moduleListLayout.addWidget(moduleLabel)

        self.moduleList = QListWidget()
        self.moduleList.currentItemChanged.connect(self.moduleSelectionChanged)
        moduleListLayout.addWidget(self.moduleList)

        # list of cell packs
        moduleInfoLayout = QVBoxLayout()
        selectionLayout.addLayout(moduleInfoLayout)

        cellLabel = QLabel("Available cell packs:")
        moduleInfoLayout.addWidget(cellLabel)

        self.cellList = QListWidget()
        self.cellList.currentItemChanged.connect(self.cellPackSelectionChanged)
        moduleInfoLayout.addWidget(self.cellList)

        # info about modules
        moduleLabel = QLabel("Selected module info:")
        moduleInfoLayout.addWidget(moduleLabel)

        self.moduleInfo = QTextEdit()
        self.moduleInfo.setReadOnly(True)
        moduleInfoLayout.addWidget(self.moduleInfo)

        # controls
        reloadButton = QPushButton("Reload")
        reloadButton.clicked.connect(self.reloadClicked)
        mainLayout.addWidget(reloadButton)

        buttonLayout = QHBoxLayout()
        mainLayout.addLayout(buttonLayout)

        exitButton = QPushButton("Exit")
        exitButton.clicked.connect(self.exitClicked)
        buttonLayout.addWidget(exitButton)

        buttonLayout.addStretch()

        self.beginButton = QPushButton("Begin")
        self.beginButton.setDisabled(True)
        self.beginButton.clicked.connect(self.beginClicked)
        buttonLayout.addWidget(self.beginButton)

        moduleIconSize = QSize(32, 32)
        self.moduleList.setIconSize(moduleIconSize)
        self.cellList.setIconSize(moduleIconSize)

        self.reloadClicked()

    def findPackages(self):
        path = os.path.join(getFilePath(), "packages")

        (self.executors, self.renderers, self.environments, self.cellPacks, self.loaders, self.loaderData) = ModuleFinder.removeJSONsWithoutDependencies(ModuleFinder.findPackageJSONs(path)        )

    def populateModuleList(self):
        self.moduleList.clear()

        for environment in self.environments:
            item = listItemBuilder(environment)
            item.setData(
                Qt.ItemDataRole.UserRole,
                environment
            )
            self.moduleList.addItem(item)

    def moduleSelectionChanged(self, currentItem, previousItem):
        self.unselectCellPack()
        self.cellList.clear()
        self.selectedCells = []

        self.selectedEnvironment = None
        self.selectedRenderer = None
        self.selectedExecutor = None

        if currentItem is None:
            self.setModuleInfoText("")
            self.beginButton.setDisabled(True)
            return

        environment = currentItem.data(Qt.ItemDataRole.UserRole)

        if environment is None:
            self.setModuleInfoText("")
            self.beginButton.setDisabled(True)
            return

        self.selectedEnvironment = environment
        dependenciesAvailable = self.selectEnvironmentDependencies(environment)

        imageWidth = self.moduleList.iconSize().width()
        configurationText = configurationInfoBuilder(self.selectedEnvironment, self.selectedRenderer, self.selectedExecutor, imageWidth)

        self.setModuleInfoText(configurationText)
        self.populateCellPackList(environment)
        self.beginButton.setEnabled(dependenciesAvailable)

    def populateCellPackList(self, selectedModule):
        if selectedModule["package type"] != "environment":
            return

        self.cellList.clear()
        self.selectedCells = []

        for cellPack in self.cellPacks:
            if cellPack["environment class"] == selectedModule["package class"]:
                item = listItemBuilder(cellPack)
                self.cellList.addItem(item)
                self.selectedCells.append(cellPack)


    def cellPackSelectionChanged(self, currentItem, previousItem):
        if currentItem is None:
            if self.selectedEnvironment is not None:
                imageWidth = self.moduleList.iconSize().width()
                configurationText = configurationInfoBuilder(self.selectedEnvironment, self.selectedRenderer, self.selectedExecutor, imageWidth)
                self.setModuleInfoText(configurationText)

            return

        packIndex = self.cellList.row(currentItem)

        if packIndex < 0 or packIndex >= len(self.selectedCells):
            return

        cellPack = self.selectedCells[packIndex]
        self.setModuleInfoText(moduleInfoBuilder(cellPack))


    def selectEnvironmentDependencies(self, environment):
        rendererClass = environment.get("renderer class")
        executorClass = environment.get("executor class")
    
        self.selectedRenderer = next(
            (
                renderer
                for renderer in self.renderers
                if renderer.get("package class") == rendererClass
            ),
            None
        )
    
        self.selectedExecutor = next(
            (
                executor
                for executor in self.executors
                if executor.get("package class") == executorClass
            ),
            None
        )
    
        return (
            self.selectedRenderer is not None
            and self.selectedExecutor is not None
        )

    def setModuleInfoText(self, text):
        self.moduleInfo.setHtml(text)

    def reloadClicked(self):
        self.findPackages()
        self.moduleList.clear()
        self.cellList.clear()
        self.unselectModule()
        self.unselectCellPack()
        self.setModuleInfoText("")
        self.populateModuleList()
        self.beginButton.setDisabled(True)

    def unselectModule(self):
        self.moduleList.clearSelection()

    def unselectCellPack(self):
        self.cellList.clearSelection()

    def beginClicked(self):
        if (self.selectedRenderer is None or self.selectedExecutor is None or self.selectedEnvironment is None):
            return

        loaderList = []
        loaderDataList = []

        for loader in self.loaders:
            environmentClass = loader["environment class"]

            if (
                environmentClass == self.selectedEnvironment["package class"]
                or environmentClass == "any"
            ):
                dataList = []

                for loaderDatum in self.loaderData:
                    if (
                        loaderDatum["loader class"]
                        == loader["package class"]
                        and loaderDatum["environment class"]
                        == self.selectedEnvironment["package class"]
                    ):
                        dataList.append(loaderDatum)

                if len(dataList) > 0:
                    loaderList.append(loader)
                    loaderDataList.append(dataList)

        mainScreen = MainScreen(
            self.selectedExecutor,
            self.selectedRenderer,
            self.selectedEnvironment,
            self.selectedCells,
            loaderList,
            loaderDataList
        )

        self.setCentralWidget(mainScreen)
        self.resize(1000, 750)

    def exitClicked(self):
        self.close()  

class MainScreen(QMainWindow):
    def __init__(self, executorData, rendererData, environmentData, cellPackDataList, loaderList, loaderDataList):
        super().__init__()
        self.loaderList = loaderList
        self.loaderDataList = loaderDataList
        centralWidget = QWidget(self)
        self.setCentralWidget(centralWidget)
        mainLayout = QHBoxLayout(centralWidget)

        self.pressedKeys = set()
        self.stepCount = 0

        # timers

        self.simulationTimer = QTimer()
        self.simulationTimer.setInterval(250)
        self.simulationTimer.timeout.connect(self.simulationTimerTriggered)
        self.simulationTimer.stop()

        self.inputTimer = QTimer()
        self.inputTimer.setInterval(16)
        self.inputTimer.timeout.connect(self.keyRepeat)

        # toolbar

        toolbar = QToolBar()
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.addToolBar(toolbar)

        iconPath = os.path.join(getFilePath(), "icons")

        playAction = QAction(QIcon(os.path.join(iconPath, "play.png")), "Play", self)
        toolbar.addAction(playAction)
        playAction.triggered.connect(self.startSimulation)

        pauseAction = QAction(QIcon(os.path.join(iconPath, "pause.png")), "Pause", self)
        toolbar.addAction(pauseAction)
        pauseAction.triggered.connect(self.pauseSimulation)
        pauseAction.triggered.connect(self.updateSimulationView)

        self.stepAction = QAction(QIcon(os.path.join(iconPath, "step.png")), "Step", self)
        toolbar.addAction(self.stepAction)
        self.stepAction.triggered.connect(self.stepClicked)

        stepContainer = QWidget()
        stepLayout = QVBoxLayout()
        stepLayout.setContentsMargins(0, 0, 0, 0)
        stepLayout.setSpacing(0)
        stepContainer.setLayout(stepLayout)

        stepLabel = QLabel("Steps:")
        stepLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        stepLayout.addWidget(stepLabel)

        self.stepSizeSpinBox = QSpinBox()
        self.stepSizeSpinBox.setMinimum(1)
        self.stepSizeSpinBox.setMaximum(1000)
        self.stepSizeSpinBox.setValue(1)
        self.stepSizeSpinBox.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        stepLayout.addWidget(self.stepSizeSpinBox)

        toolbar.addWidget(stepContainer)

        self.clearAction = QAction(QIcon(os.path.join(iconPath, "clear.png")), "Clear", self)
        toolbar.addAction(self.clearAction)
        self.clearAction.triggered.connect(self.clearClicked)

        self.loadDataAction = QAction(QIcon(), "Load", self)
        toolbar.addAction(self.loadDataAction)
        self.loadDataAction.triggered.connect(self.openLoaderDialog)

        toolbar.addSeparator()

        toolbar.addSeparator()

        mouseModeGroup = QActionGroup(self)
        mouseModeGroup.setExclusive(True)

        self.clickModeAction = QAction(QIcon(os.path.join(iconPath, "click.png")), "Click", self)
        self.clickModeAction.setCheckable(True)
        self.clickModeAction.setChecked(True)
        mouseModeGroup.addAction(self.clickModeAction)
        toolbar.addAction(self.clickModeAction)

        self.dragModeAction = QAction(QIcon(os.path.join(iconPath, "drag.png")), "Drag", self)
        self.dragModeAction.setCheckable(True)
        mouseModeGroup.addAction(self.dragModeAction)
        toolbar.addAction(self.dragModeAction)

        toolbar.addSeparator()

        interactionModeGroup = QActionGroup(self)
        interactionModeGroup.setExclusive(True)

        self.environmentModeAction = QAction(QIcon(os.path.join(iconPath, "environment.png")), "Environment", self)
        self.environmentModeAction.setCheckable(True)
        self.environmentModeAction.setChecked(True)
        self.environmentModeAction.toggled.connect(self.receiverChanged)
        interactionModeGroup.addAction(self.environmentModeAction)
        toolbar.addAction(self.environmentModeAction)

        self.rendererModeAction = QAction(QIcon(os.path.join(iconPath, "renderer.png")), "Renderer", self)
        self.rendererModeAction.setCheckable(True)
        interactionModeGroup.addAction(self.rendererModeAction)
        toolbar.addAction(self.rendererModeAction)


        # status bar

        bar = self.statusBar()

        self.simulationStatusLabel = QLabel()
        bar.addWidget(self.simulationStatusLabel)
        
        self.stepCountLabel = QLabel()
        bar.addPermanentWidget(self.stepCountLabel)

        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.VLine)
        bar.addPermanentWidget(separator)

        self.cellCountLabel = QLabel()
        bar.addPermanentWidget(self.cellCountLabel)


        # simulation and cell selection        

        simucellLayout = QVBoxLayout()
        mainLayout.addLayout(simucellLayout, 2)

        # simulation

        simulationLabel = QLabel("Simulation")
        simucellLayout.addWidget(simulationLabel)

        self.simulationImageLabel = SimulationLabel()
        self.simulationImageLabel.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.simulationImageLabel.setMinimumSize(1, 1)
        self.simulationImageLabel.leftClicked.connect(self.imageLeftClicked)
        self.simulationImageLabel.rightClicked.connect(self.imageRightClicked)
        self.simulationImageLabel.middleClicked.connect(self.imageMiddleClicked)
        self.simulationImageLabel.leftDragged.connect(self.imageLeftDragged)
        self.simulationImageLabel.rightDragged.connect(self.imageRightDragged)
        self.simulationImageLabel.middleDragged.connect(self.imageMiddleDragged)
        simucellLayout.addWidget(self.simulationImageLabel, 3)

        # cells

        cellLayout = QHBoxLayout()
        simucellLayout.addLayout(cellLayout, 2)

        cellListOuterLayout = QVBoxLayout()
        cellLayout.addLayout(cellListOuterLayout, 2)

        cellLabel = QLabel("Cells")
        cellListOuterLayout.addWidget(cellLabel)

        self.cellListWidget = QTreeWidget()
        self.cellListWidget.setHeaderHidden(True)
        self.cellListWidget.currentItemChanged.connect(self.cellListSelectionChanged)
        cellListOuterLayout.addWidget(self.cellListWidget)

        cellInfoLayout = QVBoxLayout()
        cellLayout.addLayout(cellInfoLayout, 1)

        self.cellInfoLabel = QLabel("Cell info")
        cellInfoLayout.addWidget(self.cellInfoLabel)

        self.cellInfo = QTextEdit()
        self.cellInfo.setReadOnly(True)
        cellInfoLayout.addWidget(self.cellInfo)


        # export functions

        exportLayout = QHBoxLayout()
        mainLayout.addLayout(exportLayout, 1)

        # cell pack exports

        cellPackExportsOuterLayout = QVBoxLayout()
        exportLayout.addLayout(cellPackExportsOuterLayout, 1)

        cellPackExportsLabel = QLabel("Cell Pack Settings")
        cellPackExportsOuterLayout.addWidget(cellPackExportsLabel)

        cellPackExports = QScrollArea()
        cellPackExports.setWidgetResizable(True)
        cellPackExports.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        cellPackExportsContainer = QWidget()
        cellPackExportsContainer.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        cellPackExports.setWidget(cellPackExportsContainer)

        self.cellPackExportsInnerLayout = QVBoxLayout()
        self.cellPackExportsInnerLayout.setAlignment(Qt.AlignmentFlag.AlignTop)
        cellPackExportsContainer.setLayout(self.cellPackExportsInnerLayout)

        cellPackExportsOuterLayout.addWidget(cellPackExports)

        # renderer and environment exports

        moduleExportsLayout = QVBoxLayout()
        exportLayout.addLayout(moduleExportsLayout, 1)

        rendererExportsOuterLayout = QVBoxLayout()
        moduleExportsLayout.addLayout(rendererExportsOuterLayout, 1)

        rendererExportsLabel = QLabel("Renderer Settings")
        rendererExportsOuterLayout.addWidget(rendererExportsLabel)

        rendererExports = QScrollArea()
        rendererExports.setWidgetResizable(True)
        rendererExportsContainer = QWidget()
        rendererExports.setWidget(rendererExportsContainer)

        self.rendererExportsInnerLayout = QVBoxLayout()
        rendererExportsContainer.setLayout(self.rendererExportsInnerLayout)

        rendererExportsOuterLayout.addWidget(rendererExports)

        environmentExportsOuterLayout = QVBoxLayout()
        moduleExportsLayout.addLayout(environmentExportsOuterLayout, 1)

        environmentExportsLabel = QLabel("Environment Settings")
        environmentExportsOuterLayout.addWidget(environmentExportsLabel)

        environmentExports = QScrollArea()
        environmentExports.setWidgetResizable(True)
        environmentExportsContainer = QWidget()
        environmentExports.setWidget(environmentExportsContainer)

        self.environmentExportsInnerLayout = QVBoxLayout()
        environmentExportsContainer.setLayout(self.environmentExportsInnerLayout)

        environmentExportsOuterLayout.addWidget(environmentExports)

        self.reload(executorData, rendererData, environmentData, cellPackDataList)

    def reload(self, executorData, rendererData, environmentData, cellPackDataList):
        self.exportTimers = []

        try:
            self.session = SimulationSession.from_metadata(
                executorData,
                rendererData,
                environmentData,
                cellPackDataList,
                self.simulationImageLabel.width(),
                self.simulationImageLabel.height(),
                self.loaderList,
                [item for loaderGroup in self.loaderDataList for item in loaderGroup],
            )
        except RuntimeError as error:
            self.loadingFailed(str(error))
            return

        self.renderer = self.session.renderer
        self.environment = self.session.environment
        self.executor = self.session.executor

        # load cell list and save cell references
        self.cellListWidget.clear()
        self.cellList = []
        self.allCellReferences = []
        for pack, foundCells in self.session.cell_pack_entries:
            self.cellList.append((None, pack))    
            packItem = treeItemBuilder(pack, bold=True)
            packItem.setData(0, Qt.ItemDataRole.UserRole, (None, pack))

            for cellIndex in range(len(foundCells)):
                self.allCellReferences.append(foundCells[cellIndex][0])
                cellEntry = foundCells[cellIndex]
                cellItem = treeItemBuilder(cellEntry[1])
                cellItem.setData(0, Qt.ItemDataRole.UserRole, cellEntry)
                packItem.addChild(cellItem)
                self.cellList.append(cellEntry)

            self.cellListWidget.addTopLevelItem(packItem)
            packItem.setExpanded(False)

        # load export functions

        # renderer exports
        self.radioGroupsRenderer = {}
        for exportFunction in self.renderer.getExportFunctions():
            element = self.buildExportElement(
                exportFunction, self.radioGroupsRenderer, refreshOnChange=True
            )
            self.rendererExportsInnerLayout.addWidget(element)
        self.rendererExportsInnerLayout.addStretch(1)

        # environment exports
        self.radioGroupsEnvironment = {}
        for exportFunction in self.environment.getExportFunctions():
            element = self.buildExportElement(exportFunction, self.radioGroupsEnvironment)
            self.environmentExportsInnerLayout.addWidget(element)
        self.environmentExportsInnerLayout.addStretch(1)

        for pack, controls in self.session.cell_pack_controls:
            control_sections = controls.sections
            if not any(section_controls for _, section_controls in control_sections):
                continue

            groupButton = QToolButton()
            groupButton.setText(pack["package name"])
            groupButton.setCheckable(True)
            groupButton.setChecked(False)
            groupButton.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            groupButton.setArrowType(Qt.ArrowType.RightArrow)
            groupButton.setSizePolicy(
                QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
            )

            groupContents = QWidget()
            groupContents.setSizePolicy(
                QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
            )
            groupLayout = QVBoxLayout(groupContents)
            groupLayout.setContentsMargins(12, 0, 0, 0)
            radioGroups = {}
            for section_name, section_controls in control_sections:
                if not section_controls:
                    continue
                if section_name is None:
                    sectionLayout = groupLayout
                else:
                    sectionGroup = QGroupBox(section_name)
                    sectionGroup.setSizePolicy(
                        QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
                    )
                    sectionLayout = QVBoxLayout(sectionGroup)
                    groupLayout.addWidget(sectionGroup)
                for exportFunction in section_controls:
                    element = self.buildExportElement(
                        exportFunction, radioGroups, refreshOnChange=True
                    )
                    element.setSizePolicy(
                        QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
                    )
                    sectionLayout.addWidget(element)
            groupLayout.addStretch(1)
            groupContents.hide()

            groupButton.toggled.connect(
                lambda expanded, contents=groupContents, button=groupButton: (
                    contents.setVisible(expanded),
                    button.setArrowType(
                        Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow
                    ),
                )
            )
            self.cellPackExportsInnerLayout.addWidget(groupButton)
            self.cellPackExportsInnerLayout.addWidget(groupContents)
        self.cellPackExportsInnerLayout.addStretch(1)

        self.possibleCellUpdate()
        self.pauseSimulation()
        
    def loadingFailed(self, message="Loading error"):
        print(message)

    def cellListSelectionChanged(self, item, previousItem=None):
        if item is None:
            return

        module = item.data(0, Qt.ItemDataRole.UserRole)
        if module is None:
            return

        self.cellInfo.setText(moduleInfoBuilder(module[1]))
        if "cell description" in module[1]:
            self.executor.selectCellBrainReference(module[0])

    def buildExportElement(self, exportFunction, radioGroups, refreshOnChange=False):
        if isinstance(exportFunction, str):
            label = QLabel("<b>" + exportFunction + "</b>")
            label.setWordWrap(True)
            return label
        
        controlElement = exportFunction.controlElement
        outputElement = None
        if controlElement == ControlElement.BUTTON:
            outputElement = QPushButton(exportFunction.name)
            outputElement.clicked.connect(exportFunction.invoke)

        elif controlElement == ControlElement.REPEATINGBUTTON:
            outputElement = QPushButton(exportFunction.name)

            timer = QTimer()
            timer.setInterval(exportFunction.additionalArguments[0])
            timer.timeout.connect(exportFunction.invoke)
            
            outputElement.pressed.connect(timer.start)
            outputElement.released.connect(timer.stop)

            self.exportTimers.append(timer)

        elif controlElement == ControlElement.RADIOBUTTON:
            outputElement = QRadioButton(exportFunction.name)

            if exportFunction.additionalArguments[0] in radioGroups:
                radioGroups[exportFunction.additionalArguments[0]].addButton(outputElement)
            else:
                newGroup = QButtonGroup()
                radioGroups[exportFunction.additionalArguments[0]] = newGroup
                newGroup.addButton(outputElement)
                outputElement.setChecked(True)
            outputElement.clicked.connect(
                lambda checked=False, function=exportFunction: function.invoke()
                if checked
                else None
            )
                
        elif controlElement == ControlElement.CHECKBOX:
            outputElement = QCheckBox(exportFunction.name)
            if exportFunction.valueSetter is not None:
                outputElement.clicked.connect(exportFunction.setValue)
            else:
                outputElement.clicked.connect(exportFunction.invoke)

        elif controlElement == ControlElement.SLIDER:
            outputElement = QWidget()
            
            outputLayout = QVBoxLayout()
            outputElement.setLayout(outputLayout)

            minimumValue = exportFunction.additionalArguments[0]
            maximumValue = exportFunction.additionalArguments[1]

            label = QLabel("<b>" + exportFunction.name + "</b>")
            label.setWordWrap(True)
            outputLayout.addWidget(label)

            rangeLayout = QHBoxLayout()
            outputLayout.addLayout(rangeLayout)
            
            lowerValueLabel = QLabel(str(minimumValue))
            rangeLayout.addWidget(lowerValueLabel)

            rangeLayout.addStretch()

            upperValueLabel = QLabel(str(maximumValue))
            rangeLayout.addWidget(upperValueLabel)


            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setMinimum(minimumValue)
            slider.setMaximum(maximumValue)
            slider.setValue(exportFunction.additionalArguments[2])
            outputLayout.addWidget(slider)

            valueLabel = QLabel(str(slider.value()))
            setValue = lambda value : valueLabel.setText(str(value))
            outputLayout.addWidget(valueLabel, alignment=Qt.AlignmentFlag.AlignHCenter)

            slider.valueChanged.connect(setValue)
            slider.valueChanged.connect(exportFunction.setValue)
            slider.valueChanged.connect(self.possibleCellUpdate)
            
        elif controlElement == ControlElement.SPINBOX:
            outputElement = QWidget()
            
            outputLayout = QVBoxLayout()
            outputElement.setLayout(outputLayout)

            label = QLabel("<b>" + exportFunction.name + "</b>")
            label.setWordWrap(True)
            outputLayout.addWidget(label)
            spinbox = QSpinBox()
            spinbox.setMinimum(exportFunction.additionalArguments[0])
            spinbox.setMaximum(exportFunction.additionalArguments[1])
            spinbox.setValue(exportFunction.additionalArguments[2])
            spinbox.valueChanged.connect(exportFunction.setValue)
            outputLayout.addWidget(spinbox)

            if refreshOnChange:
                spinbox.valueChanged.connect(self.possibleCellUpdate)

        if outputElement != None:
            if not (controlElement == ControlElement.SLIDER or controlElement == ControlElement.SPINBOX):
                if controlElement == ControlElement.REPEATINGBUTTON:
                    self.exportTimers[-1].timeout.connect(self.possibleCellUpdate)
                else:
                    outputElement.clicked.connect(self.possibleCellUpdate) # type: ignore

        return outputElement
    
    def simulationTimerTriggered(self):
        steps = self.stepSizeSpinBox.value()
        self.session.step(steps)
        self.stepCount += steps
        self.possibleCellUpdate()

    def startSimulation(self):
        self.simulationTimer.start()
        self.simulationStatusLabel.setText("Simulation: running")

    def pauseSimulation(self):
        self.simulationTimer.stop()
        self.simulationStatusLabel.setText("Simulation: paused")

    def stopSimulation(self):
        self.simulationTimer.stop()
        self.stepCount = 0
        self.simulationStatusLabel.setText("Simulation: paused")

    def updateCellCounter(self):
        cellCount = self.executor.getCellCount()
        self.cellCountLabel.setText("Cell count: " + str(cellCount))
    
    def updateSimulationView(self):
        self.simulationImageLabel.setPixmap(QPixmap.fromImage(QImage.fromData(self.renderer.render(self.executor._listCellData()))))

    def updateStepCount(self):
        stepCount = self.stepCount
        self.stepCountLabel.setText("Step: " + str(stepCount))

    def possibleCellUpdate(self):
        self.updateCellCounter()
        self.updateSimulationView()
        self.updateStepCount()

    def stepClicked(self):
        self.pauseSimulation()
        self.simulationTimerTriggered()

    def clearClicked(self):
        self.stopSimulation()
        self.session.clear_cells()
        self.possibleCellUpdate()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.renderer._setOutputResolution(self.simulationImageLabel.width(), self.simulationImageLabel.height())
        self.updateSimulationView()

    def determineReceiver(self, switch = False):
        environmentCheck = self.environmentModeAction.isChecked()
        rendererCheck = self.rendererModeAction.isChecked()
        shiftPressed = "Shift" in self.pressedKeys

        if (environmentCheck and not shiftPressed) or (rendererCheck and shiftPressed):
            if not switch:
                return self.environment
            return self.renderer
        elif (rendererCheck and not shiftPressed) or (environmentCheck and shiftPressed):
            if not switch:
                return self.renderer
            return self.environment
        else:
            return None
        
    def processCoordinates(self, x, y):
        receiver = self.determineReceiver()

        if receiver == self.environment:
            return self.renderer.convertFromImageCoordinates(x, y)
        elif receiver == self.renderer:
            return (x, y)

    def imageLeftClicked(self, x, y):
        receiver = self.determineReceiver()
        processedCoordinates = self.processCoordinates(x, y)
        if not receiver or not processedCoordinates:
            return
        
        self.originalLeft = processedCoordinates
        if self.clickModeAction.isChecked():
            receiver._primaryClick(processedCoordinates)
        self.possibleCellUpdate()

    def imageRightClicked(self, x, y):
        receiver = self.determineReceiver()
        processedCoordinates = self.processCoordinates(x, y)
        if not receiver or not processedCoordinates:
            return
        
        self.originalRight = processedCoordinates
        if self.clickModeAction.isChecked():
            receiver._secondaryClick(processedCoordinates)
        self.possibleCellUpdate()

    def imageMiddleClicked(self, x, y):
        receiver = self.determineReceiver()
        processedCoordinates = self.processCoordinates(x, y)
        if not receiver or not processedCoordinates:
            return
        
        self.originalMiddle = processedCoordinates
        if self.clickModeAction.isChecked():
            receiver._tertiaryClick(processedCoordinates)
        self.possibleCellUpdate()

    def imageLeftDragged(self, x, y):
        if not self.dragModeAction.isChecked(): return
        receiver = self.determineReceiver()
        processedCoordinates = self.processCoordinates(x, y)
        if not receiver or not processedCoordinates:
            return
        
        receiver._primaryDrag(self.originalLeft, processedCoordinates)
        self.originalLeft = processedCoordinates
        self.possibleCellUpdate()

    def imageRightDragged(self, x, y):
        if not self.dragModeAction.isChecked(): return
        receiver = self.determineReceiver()
        processedCoordinates = self.processCoordinates(x, y)
        if not receiver or not processedCoordinates:
            return
        
        receiver._secondaryDrag(self.originalRight, processedCoordinates)
        self.originalRight = processedCoordinates
        self.possibleCellUpdate()

    def imageMiddleDragged(self, x, y):
        if not self.dragModeAction.isChecked(): return
        receiver = self.determineReceiver()
        processedCoordinates = self.processCoordinates(x, y)
        if not receiver or not processedCoordinates:
            return
        
        receiver._tertiaryDrag(self.originalMiddle, processedCoordinates)
        self.originalMiddle = processedCoordinates
        self.possibleCellUpdate()
        

    def showEvent(self, event):
        super().showEvent(event)
        self.renderer._setOutputResolution(self.simulationImageLabel.width(), self.simulationImageLabel.height())
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFocus()
        self.updateSimulationView()

    def keyPressEvent(self, event: QKeyEvent):
        pressedKey = event.key()
        keyName = Qt.Key(pressedKey).name[4:]
        receiver = self.determineReceiver()
        if not receiver:
            return

        if keyName not in self.pressedKeys:
            if len(self.pressedKeys) == 0:
                self.inputTimer.start()

            self.pressedKeys.add(keyName)
            if keyName == "Shift":
                self.receiverChanged()
            elif keyName == "F":
                if self.clickModeAction.isChecked():
                    self.dragModeAction.setChecked(True)
                else:
                    self.clickModeAction.setChecked(True)
            elif keyName == "R":
                if self.environmentModeAction.isChecked():
                    self.rendererModeAction.setChecked(True)
                else:
                    self.environmentModeAction.setChecked(True)
            else:
                receiver._keyPressed(keyName)
                

        self.possibleCellUpdate()

    def keyRepeat(self):
        receiver = self.determineReceiver()
        if not receiver:
            return

        for keyName in self.pressedKeys:
            if keyName != "Shift":
                receiver._keyHeld(keyName)

        self.possibleCellUpdate()

    def keyReleaseEvent(self, event: QKeyEvent):
        if event.isAutoRepeat():
            return
        
        releasedKey = event.key()
        keyName = Qt.Key(releasedKey).name[4:]
        receiver = self.determineReceiver()
        if not receiver:
            return

        if keyName in self.pressedKeys:
            self.pressedKeys.remove(keyName)

            if keyName == "Shift":
                self.receiverChanged()
            else:
                receiver._keyReleased(keyName)

        if len(self.pressedKeys) == 0:
            self.inputTimer.stop()

        self.possibleCellUpdate()

    def releaseAllKeys(self, receiver):
        keepShift = "Shift" in self.pressedKeys
        for keyName in self.pressedKeys:
            if keyName != "Shift":
                receiver._keyReleased(keyName)
        
        self.pressedKeys.clear()

        if keepShift:
            self.pressedKeys.add("Shift")

    def receiverChanged(self):
        oldReceiver = self.determineReceiver(True)
        self.releaseAllKeys(oldReceiver)
        self.simulationImageLabel.receiverChanged()

    def openLoaderDialog(self):
        # We pass self.cellList so the dialog knows exactly what cell classes the current environment has loaded
        dialog = LoaderDialog(self.loaderList, self.loaderDataList, self.cellList, self)
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            selectedLoader = dialog.selectedLoader
            selectedData = dialog.selectedLoaderData
            
            if not selectedData:
                return
            
            self.stopSimulation()
            self.stepCount = 0

            self.session.load_template(selectedLoader, selectedData)
            
            #print(f"Executing Load: {selectedData['package name']} via {selectedLoader['package name']}")
            self.possibleCellUpdate()


class SimulationLabel(QLabel):
    leftClicked = pyqtSignal(int, int)
    rightClicked = pyqtSignal(int, int)
    middleClicked = pyqtSignal(int, int)

    leftDragged = pyqtSignal(int, int)
    rightDragged = pyqtSignal(int, int)
    middleDragged = pyqtSignal(int, int)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.leftDragging = False
        self.rightDragging = False
        self.middleDragging = False

    def sizeHint(self):
        if self.width() > 0:
            width = self.width()
        else:
            width = 100

        if self.height() > 0:
            height = self.height()
        else:
            height = 100

        return QSize(width, height)

    def mousePressEvent(self, event: QMouseEvent):
        x = int(event.position().x())
        y = int(event.position().y())
        if event.button() == Qt.MouseButton.LeftButton:
            self.leftDragging = True
            self.leftClicked.emit(x, y)
            self.leftDragged.emit(x, y)

        if event.button() == Qt.MouseButton.RightButton:
            self.rightDragging = True
            self.rightClicked.emit(x, y)
            self.rightDragged.emit(x, y)

        if event.button() == Qt.MouseButton.MiddleButton:
            self.middleDragging = True
            self.middleClicked.emit(x, y)
            self.middleDragged.emit(x, y)

    def mouseMoveEvent(self, event: QMouseEvent):
        x = int(event.position().x())
        y = int(event.position().y())
        if self.leftDragging:
            self.leftDragged.emit(x, y)

        if self.rightDragging:
            self.rightDragged.emit(x, y)

        if self.middleDragging:
            self.middleDragged.emit(x, y)

    def mouseReleaseEvent(self, event:QMouseEvent):
        if self.leftDragging and event.button() == Qt.MouseButton.LeftButton:
            self.leftDragging = False

        if self.rightDragged and event.button() == Qt.MouseButton.RightButton:
            self.rightDragging = False

        if self.middleDragging and event.button() == Qt.MouseButton.MiddleButton:
            self.middleDragging = False

    def receiverChanged(self):
        self.leftDragging = False
        self.middleDragging = False
        self.rightDragging = False


def getFilePath():
    if getattr(sys, "frozen", False):
        path = os.path.dirname(sys.executable)
    else:
        path = os.path.dirname(os.path.abspath(__file__))

    return path

def listItemBuilder(metadata, spaceWidth = 0, bold = False):
    if "package image path" in metadata and os.path.exists(metadata["package image path"]):
        imagePath = metadata["package image path"]
    elif "cell image path" in metadata and os.path.exists(metadata["cell image path"]):
        imagePath = metadata["cell image path"]
    else:
        imagePath = os.path.join(getFilePath(), "icons", "missing.png")

    if "package name" in metadata:
        text = metadata["package name"]
    elif "cell name" in metadata:
        text = metadata["cell name"]

    item = QListWidgetItem(QIcon(imagePath), " " * spaceWidth + text)
    font = QFont()
    font.setBold(bold)
    item.setFont(font)

    return item

def treeItemBuilder(metadata, bold=False):
    listItem = listItemBuilder(metadata, bold=bold)
    item = QTreeWidgetItem([listItem.text()])
    item.setIcon(0, listItem.icon())
    item.setFont(0, listItem.font())
    return item

def moduleInfoBuilder(metadata):
    infoText = "<b>"
    if "package name" in metadata:
        infoText += metadata['package name']
    elif "cell name" in metadata:
        infoText += metadata['cell name']
    else:
        infoText += "Name missing"
    infoText += "</b><br>"

    if "author name" in metadata:
        infoText += "by: "
        infoText += metadata["author name"]
        infoText += "<br>"

    infoText += "<br>"

    if "package description" in metadata:
        infoText += metadata["package description"]
    elif "cell description" in metadata:
        infoText += metadata["cell description"]

    return infoText

def moduleImageBuilder(metadata, width=32):
    imagePath = metadata.get("package image path")

    if not imagePath or not os.path.exists(imagePath):
        imagePath = os.path.join(getFilePath(), "icons", "missing.png")

    imageUrl = QUrl.fromLocalFile(os.path.abspath(imagePath)).toString()

    return f'<img src="{html.escape(imageUrl)}" width="{width}">'

def configurationInfoBuilder(environment, renderer, executor, imageWidth=32):
    infoText = moduleInfoBuilder(environment)
    infoText += "<hr>"
    infoText += "<h3>Configuration</h3>"

    rendererClass = environment.get("renderer class")
    executorClass = environment.get("executor class")

    infoText += configurationModuleInfoBuilder("Renderer", renderer, rendererClass, imageWidth)
    infoText += configurationModuleInfoBuilder("Executor", executor, executorClass, imageWidth)

    return infoText



def configurationModuleInfoBuilder(moduleType, metadata, requiredClass, imageWidth=32):
    if metadata is None:
        missingName = requiredClass or "Unknown module"
        return f'<h4>{html.escape(moduleType)}</h4><p style="color: #c00000;">Missing: {html.escape(str(missingName))}</p>'

    moduleName = metadata.get("package name", f"Unnamed {moduleType.lower()}")
    authorName = metadata.get("author name")
    description = metadata.get("package description")
    imageHtml = moduleImageBuilder(metadata, imageWidth)

    infoText = f"<h4>{html.escape(moduleType)}</h4>"
    infoText += '<table cellspacing="0" cellpadding="0"><tr>'
    infoText += f'<td valign="middle">{imageHtml}</td>'
    infoText += '<td width="8"></td>'
    infoText += f'<td valign="middle"><b>{html.escape(str(moduleName))}</b></td>'
    infoText += "</tr></table>"

    if authorName:
        infoText += f"by: {html.escape(str(authorName))}<br>"

    if description:
        infoText += f"<p>{html.escape(str(description))}</p>"

    return infoText

class LoaderDialog(QDialog):
    def __init__(self, loaderList, loaderDataList, availableCells, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Load Configuration")
        self.resize(700, 500)
        
        self.loaderList = loaderList
        self.loaderDataList = loaderDataList
        self.availableCells = availableCells
        
        self.selectedLoader = None
        self.selectedLoaderData = None
        
        self.initUI()
        self.populateList()

    def initUI(self):
        # Change the main layout to vertical to stack the content above the buttons
        mainLayout = QVBoxLayout(self)
        
        # Top section: horizontal layout for list and info side-by-side
        topContentLayout = QHBoxLayout()
        mainLayout.addLayout(topContentLayout)
        
        # Left side of top content: Unified hierarchy selection
        selectionLayout = QVBoxLayout()
        topContentLayout.addLayout(selectionLayout, 1)
        
        selectionLayout.addWidget(QLabel("Available Packages:"))
        self.listWidget = QListWidget()
        self.listWidget.currentItemChanged.connect(self.selectionChanged)
        selectionLayout.addWidget(self.listWidget)
        
        # Right side of top content: Info box
        infoLayout = QVBoxLayout()
        topContentLayout.addLayout(infoLayout, 1)
        
        infoLayout.addWidget(QLabel("Selected Package Info:"))
        self.infoText = QTextEdit()
        self.infoText.setReadOnly(True)
        infoLayout.addWidget(self.infoText)
        
        # Bottom section: Buttons spanning the entire width
        buttonLayout = QHBoxLayout()
        mainLayout.addLayout(buttonLayout)
        
        self.cancelButton = QPushButton("Cancel")
        self.cancelButton.clicked.connect(self.reject)
        buttonLayout.addWidget(self.cancelButton)
        
        # This stretch acts as the spacer, pushing the buttons to opposite edges
        buttonLayout.addStretch()
        
        self.loadButton = QPushButton("Load")
        self.loadButton.setDisabled(True)
        self.loadButton.clicked.connect(self.loadClicked)
        buttonLayout.addWidget(self.loadButton)

    def populateList(self):
        self.listItems = []
        
        for i, loader in enumerate(self.loaderList):
            # Add the loader as a bold parent item
            item = listItemBuilder(loader, bold=True)
            self.listWidget.addItem(item)
            self.listItems.append(("loader", loader))
            
            # Add the associated loader data as indented child items
            for data in self.loaderDataList[i]:
                dataItem = listItemBuilder(data, spaceWidth=3)
                self.listWidget.addItem(dataItem)
                self.listItems.append(("loader data", data))

    def selectionChanged(self, item):
        index = self.listWidget.row(item)
        if index == -1: return
        
        itemType, packageData = self.listItems[index]
        self.infoText.setText(moduleInfoBuilder(packageData))
        
        if itemType == "loader data":
            self.selectedLoaderData = packageData
            # Backtrack to find the parent loader
            for prevIndex in range(index, -1, -1):
                if self.listItems[prevIndex][0] == "loader":
                    self.selectedLoader = self.listItems[prevIndex][1]
                    break
            self.loadButton.setEnabled(True)
        else:
            self.selectedLoader = packageData
            self.selectedLoaderData = None
            self.loadButton.setDisabled(True)

    def loadClicked(self):
        if not self.selectedLoaderData:
            return
            
        # Check completeness against loaded cells in the MainScreen
        requiredCells = self.selectedLoaderData.get("cell classes", [])
        availableCellClasses = []
        for cellClassRef, cellTypeData in self.availableCells:
            if cellClassRef is not None and "cell class" in cellTypeData:
                availableCellClasses.append(cellTypeData["cell class"])
                
        missingCells = [cls for cls in requiredCells if cls not in availableCellClasses]
        
        if missingCells:
            msg = (f"The selected loader data is incomplete. The following cell classes are missing "
                   f"from your current environment:\n\n{', '.join(missingCells)}\n\n"
                   f"Do you want to load it anyway without the missing cells?")
            reply = QMessageBox.warning(
                self, 
                "Incomplete Loader Data", 
                msg, 
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
            )
            
            if reply == QMessageBox.StandardButton.Cancel:
                return
                
        self.accept()