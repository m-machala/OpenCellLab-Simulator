import os

import ModuleFinder
from ExportFunctions import ModuleControls


class SimulationSession:
    def __init__(
        self,
        renderer,
        environment,
        executor,
        cell_pack_entries=None,
        loader_packages=None,
        loader_data=None,
        cell_pack_controls=None,
    ):
        self.renderer = renderer
        self.environment = environment
        self.executor = executor
        self.cell_pack_entries = list(cell_pack_entries or [])
        self.loader_packages = list(loader_packages or [])
        self.loader_data = list(loader_data or [])
        self.cell_pack_controls = list(cell_pack_controls or [])
        self.cell_classes = [
            cell_reference
            for _, cell_entries in self.cell_pack_entries
            for cell_reference, _ in cell_entries
        ]
        self.environment_controls = ModuleControls(environment.getExportFunctions())
        self.renderer_controls = ModuleControls(renderer.getExportFunctions())
        self._step_count = 0
        self._closed = False

    @classmethod
    def from_metadata(
        cls,
        executor_data,
        renderer_data,
        environment_data,
        cell_pack_data=None,
        width=1,
        height=1,
        loader_packages=None,
        loader_data=None,
        strict_cell_packs=False,
    ):
        renderer_class = ModuleFinder.loadRenderer(renderer_data)
        executor_class = ModuleFinder.loadExecutor(executor_data)
        environment_class = ModuleFinder.loadEnvironment(environment_data)
        if renderer_class is None:
            raise RuntimeError("Could not load renderer '{}'".format(renderer_data["package name"]))
        if executor_class is None:
            raise RuntimeError("Could not load executor '{}'".format(executor_data["package name"]))
        if environment_class is None:
            raise RuntimeError("Could not load environment '{}'".format(environment_data["package name"]))

        renderer = renderer_class(width, height)
        environment = environment_class(renderer)
        executor = executor_class(environment)
        environment._setExecutor(executor)

        cell_pack_entries = []
        cell_pack_controls = []
        for pack in cell_pack_data or []:
            found_cells, export_functions = ModuleFinder.loadCellPackWithExports(pack)
            if not found_cells:
                if strict_cell_packs:
                    raise RuntimeError("Could not load cell pack '{}'".format(pack["package name"]))
                continue
            cell_pack_entries.append((pack, found_cells))
            cell_pack_controls.append((pack, ModuleControls(export_functions)))

        return cls(
            renderer,
            environment,
            executor,
            cell_pack_entries,
            loader_packages,
            loader_data,
            cell_pack_controls,
        )

    @classmethod
    def from_packages(
        cls,
        environment,
        cell_pack_names=None,
        packages_path=None,
        width=1,
        height=1,
    ):
        if packages_path is None:
            packages_path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "packages"
            )

        packages = ModuleFinder.findPackageJSONs(packages_path)
        (
            executors,
            renderers,
            environments,
            cell_packs,
            loaders,
            loader_data,
        ) = ModuleFinder.removeJSONsWithoutDependencies(packages)

        environment_data = cls._find_package(environments, environment, "environment")
        renderer_data = cls._find_package(
            renderers, environment_data["renderer class"], "renderer"
        )
        executor_data = cls._find_package(
            executors, environment_data["executor class"], "executor"
        )

        compatible_packs = [
            package
            for package in cell_packs
            if package.get("environment class") == environment_data["package class"]
        ]
        if cell_pack_names is None:
            selected_packs = compatible_packs
        else:
            if isinstance(cell_pack_names, str):
                cell_pack_names = [cell_pack_names]
            selected_packs = []
            for name in cell_pack_names:
                selected_packs.append(
                    cls._find_package(compatible_packs, name, "cell pack")
                )

        return cls.from_metadata(
            executor_data,
            renderer_data,
            environment_data,
            selected_packs,
            width,
            height,
            loaders,
            loader_data,
            strict_cell_packs=cell_pack_names is not None,
        )

    @staticmethod
    def _find_package(packages, name, package_type):
        matches = [
            package
            for package in packages
            if name in (package.get("package name"), package.get("package class"))
        ]
        if not matches:
            raise ValueError("No matching {} package found for '{}'".format(package_type, name))
        if len(matches) > 1:
            raise ValueError(
                "The {} name '{}' is ambiguous; use its package class".format(
                    package_type, name
                )
            )
        return matches[0]

    @property
    def cells(self):
        """Return live Cell references; mutate them between simulation steps."""
        return self.executor.getCells()

    def get_cell_pack_controls(self, pack_name):
        pack = self._find_package(
            [pack for pack, _ in self.cell_pack_controls], pack_name, "cell pack"
        )
        for loaded_pack, controls in self.cell_pack_controls:
            if loaded_pack is pack:
                return controls
        raise RuntimeError("Cell pack controls were not loaded")

    @property
    def step_count(self):
        return self._step_count

    def step(self, count=1):
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise ValueError("Step count must be a non-negative integer")
        for _ in range(count):
            self.stepSimulation()
        return self._step_count

    def stepSimulation(self):
        if self._closed:
            raise RuntimeError("Cannot step a closed simulation session")
        self.executor._cycleCells()
        self._step_count += 1
        return self._step_count

    def add_cell(self, cell):
        if self._closed:
            raise RuntimeError("Cannot add cells to a closed simulation session")
        self.executor.addCell(cell)
        self.cells_changed()

    def remove_cell(self, cell):
        if self._closed:
            raise RuntimeError("Cannot remove cells from a closed simulation session")
        self.executor.removeCell(cell)
        self.cells_changed()

    def cells_changed(self):
        if self._closed:
            raise RuntimeError("Cannot update cells in a closed simulation session")
        self.executor.cellsChangedManually()

    def clear_cells(self):
        if self._closed:
            raise RuntimeError("Cannot clear cells in a closed simulation session")
        self.executor.clearCells()

    def load_template(self, loader, data, replace=True):
        if self._closed:
            raise RuntimeError("Cannot load a template into a closed simulation session")
        if isinstance(loader, str):
            loader = self._find_package(self.loader_packages, loader, "loader")
        if isinstance(loader, dict):
            loader_class = ModuleFinder.loadLoader(loader)
            if loader_class is None:
                raise RuntimeError("Could not load loader '{}'".format(loader["package name"]))
        else:
            loader_class = loader

        if isinstance(data, dict):
            if data.get("loader class") and data["loader class"] != loader_class.__name__:
                raise ValueError("Template data does not belong to the selected loader")
            data_path = data["package path"]
        else:
            data_path = os.fspath(data)

        if replace:
            self.clear_cells()
        loader_instance = loader_class(self.executor, self.environment)
        loader_instance.load(data_path, self.cell_classes)
        self.cells_changed()

    def close(self):
        if self._closed:
            return
        close_executor = getattr(self.executor, "close", None)
        if callable(close_executor):
            close_executor()
        self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
