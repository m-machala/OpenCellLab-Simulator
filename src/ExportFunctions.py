from enum import Enum
import re

class ControlElement(Enum):
    # no additional arguments. function does not need input variables
    BUTTON = 1
    # one additional argument: time between function activations in ms. function does not need input variables
    REPEATINGBUTTON = 2
    # group name as an additional argument. determined which other buttons turn off once this button gets pressed. function does not need input variables
    RADIOBUTTON = 3
    # no additional arguments. function does not need input variables
    CHECKBOX = 4
    # three additional arguments: bottom value, top value, starting value. all have to be whole numbers. the bottom value has to be lower than the top value
    # function needs one input variable (it will only receive integers)
    SLIDER = 5
    # same as slider
    SPINBOX = 6

class ExportFunction():
    def __init__(
        self,
        functionReference,
        name,
        controlElement,
        additionalArguments=None,
        identifier=None,
        valueGetter=None,
        valueSetter=None,
    ):
        if identifier is not None and (not isinstance(identifier, str) or not identifier):
            raise ValueError("Explicit control identifiers must be non-empty strings")
        self.functionReference = functionReference
        self.name = name
        self.controlElement = controlElement
        self.additionalArguments = list(additionalArguments or [])
        self.identifier = identifier or self._identifierFromName(name)
        self.identifierIsExplicit = identifier is not None
        self.valueGetter = valueGetter
        self.valueSetter = valueSetter

    @staticmethod
    def _identifierFromName(name):
        identifier = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
        return identifier or "control"

    def getValue(self):
        if self.valueGetter is None:
            raise ValueError("Control '{}' does not expose its current value".format(self.identifier))
        return self.valueGetter()

    def setValue(self, value):
        if self.controlElement in (ControlElement.SLIDER, ControlElement.SPINBOX):
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError("Control '{}' requires an integer value".format(self.identifier))
            minimum, maximum = self.additionalArguments[:2]
            if value < minimum or value > maximum:
                raise ValueError(
                    "Control '{}' must be between {} and {}".format(
                        self.identifier, minimum, maximum
                    )
                )
            setter = self.valueSetter or self.functionReference
            setter(value)
            return

        if self.controlElement == ControlElement.CHECKBOX:
            if not isinstance(value, bool):
                raise TypeError("Control '{}' requires a boolean value".format(self.identifier))
            if self.valueSetter is None:
                raise TypeError(
                    "Control '{}' does not expose a boolean setter".format(self.identifier)
                )
            self.valueSetter(value)
            return

        if self.controlElement == ControlElement.RADIOBUTTON:
            if not isinstance(value, bool):
                raise TypeError("Control '{}' requires a boolean value".format(self.identifier))
            if value:
                self.invoke()
            return

        raise TypeError("Control '{}' is an action, not a settable value".format(self.identifier))

    def invoke(self):
        if self.controlElement not in (
            ControlElement.BUTTON,
            ControlElement.REPEATINGBUTTON,
            ControlElement.RADIOBUTTON,
            ControlElement.CHECKBOX,
        ):
            raise TypeError("Control '{}' is not an action".format(self.identifier))
        return self.functionReference()


class ModuleControls:
    def __init__(self, exportFunctions):
        self._controls = {}
        self._sections = []
        current_section = None
        controls = []
        for control in exportFunctions:
            if isinstance(control, str):
                current_section = [control, []]
                self._sections.append(current_section)
                continue
            if current_section is None:
                current_section = [None, []]
                self._sections.append(current_section)
            controls.append((control, current_section))

        explicit_ids = [
            control.identifier
            for control, _ in controls
            if isinstance(control, ExportFunction) and control.identifierIsExplicit
        ]
        seen_explicit_ids = set()
        for identifier in explicit_ids:
            if identifier in seen_explicit_ids:
                raise ValueError(
                    "Duplicate explicit module control identifier: {}".format(identifier)
                )
            seen_explicit_ids.add(identifier)

        for control, section in controls:
            if not isinstance(control, ExportFunction):
                raise TypeError("Module controls must be ExportFunction instances or section labels")
            identifier = control.identifier
            if not control.identifierIsExplicit:
                base_identifier = identifier
                suffix = 2
                while identifier in self._controls or identifier in explicit_ids:
                    identifier = "{}_{}".format(base_identifier, suffix)
                    suffix += 1
                control.identifier = identifier
            self._controls[identifier] = control
            section[1].append(control)

    def __iter__(self):
        return iter(self._controls.values())

    @property
    def sections(self):
        return tuple(
            (name, tuple(controls))
            for name, controls in self._sections
        )

    def __contains__(self, identifier):
        return identifier in self._controls

    def get(self, identifier):
        try:
            return self._controls[identifier]
        except KeyError:
            raise KeyError("Unknown module control: {}".format(identifier))

    def describe(self):
        descriptions = []
        for section_name, controls in self.sections:
            for control in controls:
                description = {
                    "id": control.identifier,
                    "name": control.name,
                    "type": control.controlElement.name.lower(),
                    "arguments": list(control.additionalArguments),
                }
                if section_name is not None:
                    description["section"] = section_name
                if control.valueGetter is not None:
                    description["value"] = control.getValue()
                descriptions.append(description)
        return descriptions

    def set_value(self, identifier, value):
        return self.get(identifier).setValue(value)

    def invoke(self, identifier):
        return self.get(identifier).invoke()