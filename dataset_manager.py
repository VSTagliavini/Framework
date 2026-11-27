import types
import numpy as np
import pandas as pd

from DatabaseManager import DatabaseManager, CheckString, GetMachine

import importlib.util
from pathlib import Path
import sys

def LoadSampler(path, name):
    path = Path(path).resolve()
    instruction = f"{path.stem}_{id(path)}"
    spec = importlib.util.spec_from_file_location(instruction, path)

    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot create a module specification for {path}")
    file = importlib.util.module_from_spec(spec)
    sys.modules[instruction] = file
    spec.loader.exec_module(file)

    cls = getattr(file, name, None)
    if not isinstance(cls, type):
        raise AttributeError(
            f"{name!r} is not a class defined in {path}"
        )
    
    return cls

class DatasetManager:
    def __init__(self, sampling_method, device_name, objective_function, num_parameters, database=None):
        CheckString(sampling_method.__name__, 'sampling_method')
        self.sampling_method = sampling_method

        CheckString(device_name, 'device_name')
        self.device_name = device_name

        if type(objective_function) != types.FunctionType:
            raise Exception(f'function must be of type function, received {type(objective_function)} - {objective_function}')
        CheckString(objective_function.__name__, 'objective_function name')
        self.function = objective_function

        if not isinstance(num_parameters, int):
            raise Exception(f'num_parameters must be integer, received {type(num_parameters)} - {num_parameters}')
        if num_parameters <= 0:
            raise Exception(f'num_parameters must be greater than 0, received {num_parameters}')
        self.num_parameters = num_parameters

        if database == None:
            self.db = DatabaseManager()
        else:
            CheckString(database, 'database')
            self.db = DatabaseManager(database)

    def GenerateDataset(self, name, points, parameters=None):
        if not self.db.RetrieveMachineID(self.device_name):
            machine = self.db.InsertMachine(GetMachine(self.device_name))
        else:
            machine = self.db.RetrieveMachineID(self.device_name)
        if not self.db.RetrieveProgramID(self.function.__name__):
            program = self.db.InsertProgram(self.function.__name__, self.num_parameters)
        else:
            program = self.db.RetrieveProgramID(self.function.__name__)
        if not self.db.RetrieveDatasetGeneratorID(self.sampling_method.__name__):
            dataset_generator = self.db.InsertDatasetGenerator(self.sampling_method.__name__)
        else:
            dataset_generator = self.db.RetrieveDatasetGeneratorID(self.sampling_method.__name__)

        if parameters != None:
            generator = self.sampling_method(*parameters)
        else:
            generator = self.sampling_method()
        data = generator.generate(points, self.num_parameters)

        if self.db.RetrieveDatasetID(name) != None:
            return None
        
        for i in range(len(data)):
            data[i] = np.append(data[i], self.function(data[i]))
        data = pd.DataFrame(data, columns=[f'in_{d}' for d in range(self.num_parameters)]+['out'])

        return self.db.InsertDataset(name, dataset_generator, program, machine, data)

    def GetDataset(self, id):
        return self.db.RetrieveDataset(id)
    def RemoveDataset(self, id):
        self.db.RemoveDataset(id)
