import os
import re
import psutil
import platform
import sqlite3 as sql
import pandas as pd
from pathlib import Path

def CheckString(name, function):
    if not isinstance(name, str):
        raise Exception(f'{function} must be of type str, received {type(name)}')
    if len(name) > 32:
        raise Exception(f'maximum {function} length is 32 characters, received {len(name)}')
    if len(name) == 0:
        raise Exception(f'{function} must have at least one character, received empty string')
    if not name.isalnum():
        special_characters = set(re.findall(r"[^a-zA-Z0-9\s]", name))
        raise Exception(f'{function} must be an alphanumeric string, received string with {special_characters}')

def GetMachine(device_name):
        net_stats = psutil.net_if_stats()
        net_speeds = [net_stats[a].mtu for a in net_stats]
        while len(net_speeds) < 5:
            net_speeds.append(0)
        
        m = {
            'NAME':                     device_name,
            'OS':                       platform.system()[0:32],
            'RELEASE':                  platform.release()[0:32],
            'VERSION':                  platform.version()[0:32],
            'PROCESSOR_ARCHITECTURE1':  platform.architecture()[0][0:32],
            'PROCESSOR_ARCHITECTURE2':  platform.architecture()[1][0:32],
            'INSTRUCTION_SET':          platform.machine()[0:32],
            'CPU_CORES':                psutil.cpu_count(),
            'MEMORY':                   psutil.virtual_memory().total,
            'NIC0':                     net_speeds[0],
            'NIC1':                     net_speeds[1],
            'NIC2':                     net_speeds[2],
            'NIC3':                     net_speeds[3],
            'NIC4':                     net_speeds[4],
        }
        return m

class DatabaseManager:
    def __init__(self, database='default'):
        #Checar se banco de dados existe e o criar caso contrário
        #Conectar ao banco de dados e salvar conexão para uso futuro
        CheckString(database, 'database')
        self.database = 'database/' + database

        if not os.path.isfile(self.database):
            print(f'Creating database {self.database}')
            self._initialize_tables()
        else:
            print(f'Connecting to database {self.database}')
        self.name = database
        self.db = sql.connect(self.database)
        self.cursor = self.db.cursor()

        self.remove_table = {
            'MACHINES':                 self.RemoveMachine,
            'PROGRAMS':                 self.RemoveProgram,
            'DATASET_GENERATOR':        self.RemoveDatasetGenerator,
            'DATASETS':                 self.RemoveDataset,
            'APPROXIMATION_TECHNIQUES': self.RemoveApproxTech,
            'APPROXIMATIONS':           self.RemoveApproxHist,
            'APPROXIMATION_METRICS':    self.RemoveApproxPrec,
            'AUTOTUNING_TECHNIQUES':    self.RemoveAutotuningTech,
            'OPTIMIZATIONS':            self.RemoveAutotuningHist,
            'OPTIMIZATION_PERFORMANCE': self.RemoveAutotuningPerf
        }

    def _initialize_tables(self):
        db = sql.connect(self.database)
        cursor = db.cursor()
        query = """
            CREATE TABLE MACHINES(
                ID                          INTEGER PRIMARY KEY,
                NAME                        TEXT(32),
                OS                          TEXT(32),
                RELEASE                     TEXT(32),
                VERSION                     TEXT(32),
                PROCESSOR_ARCHITECTURE1     TEXT(32),
                PROCESSOR_ARCHITECTURE2     TEXT(32),
                INSTRUCTION_SET             TEXT(32),
                CPU_CORES                   INTEGER,
                MEMORY                      BIGINT,
                NIC0                        INTEGER,
                NIC1                        INTEGER,
                NIC2                        INTEGER,
                NIC3                        INTEGER,
                NIC4                        INTEGER
            );
        """
        cursor.execute(query)
        query = f"""
            CREATE TABLE PROGRAMS(
                ID          INTEGER PRIMARY KEY,
                NAME        TEXT(32),
                DIMENSIONS  INTEGER
            );
        """
        cursor.execute(query)
        query = f"""
            CREATE TABLE DATASET_GENERATOR(
                ID                          INTEGER PRIMARY KEY,
                NAME                        TEXT(32)
            );
        """
        cursor.execute(query)
        query = f"""
            CREATE TABLE DATASETS(
                ID          INTEGER PRIMARY KEY,
                NAME        TEXT(32),
                GENERATOR   INTEGER,
                MACHINE     INTEGER,
                PROGRAM     INTEGER,
                FOREIGN KEY (GENERATOR) REFERENCES DATASET_GENERATOR(ID),
                FOREIGN KEY (MACHINE) REFERENCES MACHINES(ID),
                FOREIGN KEY (PROGRAM) REFERENCES PROGRAMS(ID)
            );
        """
        cursor.execute(query)
        query = f"""
            CREATE TABLE APPROXIMATION_TECHNIQUES(
                ID      INTEGER PRIMARY KEY,
                NAME    TEXT(32)
            );
        """
        cursor.execute(query)

        query = f"""
            CREATE TABLE APPROXIMATIONS(
                ID          INTEGER PRIMARY KEY,
                NAME                    TEXT(32),
                PROGRAM                 INTEGER,
                TRAINING_DATASET        INTEGER,
                TESTING_DATASET         INTEGER,
                TECHNIQUE               INTEGER,
                TRAINING_TIME           INTEGER,
                TRAINING_ENERGY         INTEGER,
                TRAINING_TEMPERATURE    INTEGER,
                TRAINING_MEMORY         INTEGER,
                FOREIGN KEY (PROGRAM) REFERENCES PROGRAMS(ID),
                FOREIGN KEY (TRAINING_DATASET) REFERENCES DATASETS(ID),
                FOREIGN KEY (TESTING_DATASET) REFERENCES DATASETS(ID),
                FOREIGN KEY (TECHNIQUE) REFERENCES APPROXIMATION_TECHNIQUES(ID)
            );
        """
        cursor.execute(query)

        query = f"""
            CREATE TABLE APPROXIMATION_METRICS(
                APPROXIMATION           INTEGER PRIMARY KEY,
                --MISCELANEOUS METRICS
                FOREIGN KEY (APPROXIMATION) REFERENCES APPROXIMATIONS(ID)
            );
        """
        cursor.execute(query)
        query = f"""
            CREATE TABLE AUTOTUNING_TECHNIQUES(
                ID      INTEGER PRIMARY KEY,
                NAME    TEXT(32)
            );
        """
        cursor.execute(query)
        query = f"""
            CREATE TABLE OPTIMIZATIONS(
                ID              INTEGER PRIMARY KEY,
                NAME            TEXT(32),
                PROGRAM         INTEGER,
                AUTOTUNING      INTEGER,
                MACHINE         INTEGER,
                APPROXIMATION   INTEGER,
                DATASET         INTEGER,
                FOREIGN KEY (PROGRAM) REFERENCES PROGRAMS(ID),
                FOREIGN KEY (AUTOTUNING) REFERENCES AUTOTUNING_TECHNIQUES(ID),
                FOREIGN KEY (MACHINE) REFERENCES MACHINES(ID),
                FOREIGN KEY (APPROXIMATION) REFERENCES APPROXIMATION_TECHNIQUES(ID),
                FOREIGN KEY (DATASET) REFERENCES DATASETS(ID)
            );
        """
        cursor.execute(query)
        query = f"""
            CREATE TABLE OPTIMIZATION_PERFORMANCE(
                OPTIMIZATION    INTEGER PRIMARY KEY,
                TEMPORARY       INTEGER,
                --ADD METRICS LATER
                FOREIGN KEY (OPTIMIZATION) REFERENCES OPTIMIZATIONS(ID)
            );
        """
        cursor.execute(query)

        db.commit()

    def IsEmpty(self):
        for table in self.remove_table.keys():
            query = f"""SELECT * FROM {table};"""
            ans = self.cursor.execute(query).fetchall()
            if len(ans) > 0:
                return False
        return True

    def GetAll(self, table):
        query = f"""SELECT * FROM {table};"""
        ans = self.cursor.execute(query).fetchall()
        return ans

    def RetrieveGeneric(self, table, id):
            query = f"""SELECT * FROM {table} WHERE ID = {id};"""
            ans = self.cursor.execute(query).fetchone()
            return ans if ans != None else None
    def RetrieveGenericID(self, table, name):
        query = f"""SELECT ID FROM {table} WHERE NAME = '{name}';"""
        ans = self.cursor.execute(query).fetchone()
        return ans[0] if ans != None else None
    def RetrieveGenericFromRelation(self, table, relation, id):
        query = f"""SELECT * FROM {table} WHERE {relation} = {id};"""
        ans = self.cursor.execute(query).fetchall()
        return ans if ans != None else None
    def RemoveGeneric(self, table, id):
        self.remove_table[table](id)

    def InsertMachine(self, machine):
        CheckString(machine['NAME'], 'machine')
        if not isinstance(machine['OS'], str):
            raise Exception(f'OS parameter must be str, received {type(machine['OS'])}')
        if not isinstance(machine['RELEASE'], str):
            raise Exception(f'RELEASE parameter must be str, received {type(machine['RELEASE'])}')        
        if not isinstance(machine['VERSION'], str):
            raise Exception(f'VERSION parameter must be str, received {type(machine['VERSION'])}')
        if not isinstance(machine['PROCESSOR_ARCHITECTURE1'], str):
            raise Exception(f'PROCESSOR_ARCHITECTURE1 parameter must be str, received {type(machine['PROCESSOR_ARCHITECTURE1'])}')
        if not isinstance(machine['PROCESSOR_ARCHITECTURE2'], str):
            raise Exception(f'PROCESSOR_ARCHITECTURE2 parameter must be str, received {type(machine['PROCESSOR_ARCHITECTURE2'])}')
        if not isinstance(machine['INSTRUCTION_SET'], str):
            raise Exception(f'INSTRUCTION_SET parameter must be str, received {type(machine['INSTRUCTION_SET'])}')
        if not isinstance(machine['CPU_CORES'], int):
            raise Exception(f'CPU_CORES parameter must be int, received {type(machine['CPU_CORES'])}')
        if not isinstance(machine['MEMORY'], int):
            raise Exception(f'MEMORY parameter must be int, received {type(machine['MEMORY'])}')
        if not isinstance(machine['NIC0'], int):
            raise Exception(f'NIC0 parameter must be int, received {type(machine['NIC0'])}')
        if not isinstance(machine['NIC1'], int):
            raise Exception(f'NIC1 parameter must be int, received {type(machine['NIC1'])}')
        if not isinstance(machine['NIC2'], int):
            raise Exception(f'NIC2 parameter must be int, received {type(machine['NIC2'])}')
        if not isinstance(machine['NIC3'], int):
            raise Exception(f'NIC3 parameter must be int, received {type(machine['NIC3'])}')
        if not isinstance(machine['NIC4'], int):
            raise Exception(f'NIC4 parameter must be int, received {type(machine['NIC4'])}')

        query = f"""SELECT * FROM MACHINES WHERE NAME = '{machine['NAME']}';"""
        ans = self.cursor.execute(query).fetchone()
        if ans != None:
            return ans[0]

        query = f"""
            INSERT INTO MACHINES (
                NAME,
                OS,
                RELEASE,
                VERSION,
                PROCESSOR_ARCHITECTURE1,
                PROCESSOR_ARCHITECTURE2,
                INSTRUCTION_SET,
                CPU_CORES,
                MEMORY,
                NIC0,
                NIC1,
                NIC2,
                NIC3,
                NIC4
            ) VALUES (
                '{machine['NAME']}',
                '{machine['OS']}',
                '{machine['RELEASE']}',
                '{machine['VERSION']}',
                '{machine['PROCESSOR_ARCHITECTURE1']}',
                '{machine['PROCESSOR_ARCHITECTURE2']}',
                '{machine['INSTRUCTION_SET']}',
                {machine['CPU_CORES']},
                {machine['MEMORY']},
                {machine['NIC0']},
                {machine['NIC1']},
                {machine['NIC2']},
                {machine['NIC3']},
                {machine['NIC4']});"""
        self.cursor.execute(query)
        self.db.commit()
        return self.cursor.lastrowid
    def RetrieveMachineID(self, NAME):
        NAME = NAME[0:32]
        query = f"""SELECT ID FROM MACHINES WHERE NAME = '{NAME}';"""
        ans = self.cursor.execute(query).fetchone()
        return ans[0] if ans != None else None
    def RetrieveMachineData(self, ID):
        query = f"""SELECT NAME, OS, RELEASE, VERSION, PROCESSOR_ARCHITECTURE1, PROCESSOR_ARCHITECTURE2, INSTRUCTION_SET, CPU_CORES, MEMORY, NIC0, NIC1, NIC2, NIC3, NIC4 FROM MACHINES WHERE ID = {ID};"""
        ans = self.cursor.execute(query).fetchone()
        if ans == None:
            return None
        ans = {
            'NAME': ans[0],
            'OS': ans[1],
            'RELEASE': ans[2],
            'VERSION': ans[3],
            'PROCESSOR_ARCHITECTURE1': ans[4],
            'PROCESSOR_ARCHITECTURE2': ans[5],
            'INSTRUCTION_SET': ans[6],
            'CPU_CORES': ans[7],
            'MEMORY': ans[8],
            'NIC0': ans[9],
            'NIC1': ans[10],
            'NIC2': ans[11],
            'NIC3': ans[12],
            'NIC4': ans[13],
        }
        return ans
    def RemoveMachine(self, ID):
        query = f"""SELECT (ID) FROM DATASETS WHERE PROGRAM={ID};"""
        self.cursor.execute(query)
        children = self.cursor.fetchall()
        children = [child[0] for child in children]
        for child in children:
            self.RemoveDataset(child)
        query = f"""SELECT (ID) FROM OPTIMIZATIONS WHERE PROGRAM={ID};"""
        self.cursor.execute(query)
        children = self.cursor.fetchall()
        children = [child[0] for child in children]
        for child in children:
            self.RemoveAutotuningHist(child)

        query = f"""DELETE FROM MACHINES WHERE ID={ID};"""
        self.cursor.execute(query)
        self.db.commit()

    def InsertProgram(self, PROGRAM, DIMENSIONS):
        CheckString(PROGRAM, 'PROGRAM')
        query = f"""SELECT * FROM PROGRAMS WHERE NAME = '{PROGRAM}';"""
        ans = self.cursor.execute(query).fetchone()
        if ans != None:
            return ans[0]
        
        query = f"""INSERT INTO PROGRAMS (NAME, DIMENSIONS) VALUES ('{PROGRAM}', {DIMENSIONS});"""
        self.cursor.execute(query)
        self.db.commit()
        return self.cursor.lastrowid
    def RetrieveProgramID(self, NAME):
        NAME = NAME[0:32]
        query = f"""SELECT ID FROM PROGRAMS WHERE NAME = '{NAME}';"""
        ans = self.cursor.execute(query).fetchone()
        return ans[0] if ans != None else None
    def RetrieveProgram(self, ID):
        query = f"""SELECT * FROM PROGRAMS WHERE ID = {ID};"""
        ans = self.cursor.execute(query).fetchone()
        return ans if ans != None else None
    def RemoveProgram(self, ID):
        query = f"""SELECT (ID) FROM DATASETS WHERE PROGRAM={ID};"""
        self.cursor.execute(query)
        children = self.cursor.fetchall()
        children = [child[0] for child in children]
        for child in children:
            self.RemoveDataset(child)
        query = f"""SELECT (ID) FROM APPROXIMATIONS WHERE PROGRAM={ID};"""
        self.cursor.execute(query)
        children = self.cursor.fetchall()
        children = [child[0] for child in children]
        for child in children:
            self.RemoveApproxHist(child)
        query = f"""SELECT (ID) FROM OPTIMIZATIONS WHERE PROGRAM={ID};"""
        self.cursor.execute(query)
        children = self.cursor.fetchall()
        children = [child[0] for child in children]
        for child in children:
            self.RemoveAutotuningHist(child)

        query = f"""DELETE FROM PROGRAMS WHERE ID={ID};"""
        self.cursor.execute(query)
        self.db.commit()

    def InsertDatasetGenerator(self, NAME):
        CheckString(NAME, 'DATASET_GENERATOR')
        query = f"""SELECT * FROM DATASET_GENERATOR WHERE NAME = '{NAME}'"""
        ans = self.cursor.execute(query).fetchone()
        if ans != None:
            return ans[0]
        query = f"""INSERT INTO DATASET_GENERATOR (NAME) VALUES ('{NAME}')"""
        self.cursor.execute(query)
        self.db.commit()
        return self.cursor.lastrowid
    def RetrieveDatasetGenerator(self, ID):
        query = f"""SELECT NAME FROM DATASET_GENERATOR WHERE ID = {ID};"""
        ans = self.cursor.execute(query).fetchone()
        return ans[0] if ans != None else None
    def RetrieveDatasetGeneratorID(self, NAME):
        NAME = NAME[0:32]
        query = f"""SELECT ID FROM DATASET_GENERATOR WHERE NAME = '{NAME}';"""
        ans = self.cursor.execute(query).fetchone()
        return ans[0] if ans != None else None
    def RemoveDatasetGenerator(self, ID):
        query = f"""SELECT (ID) FROM DATASET_GENERATOR WHERE PROGRAM={ID};"""
        self.cursor.execute(query)
        children = self.cursor.fetchall()
        children = [child[0] for child in children]
        for child in children:
            self.RemoveDataset(child)

    def InsertAutotuningTech(self, TECHNIQUE):
        CheckString(TECHNIQUE, 'TECHNIQUE')
        query = f"""SELECT * FROM AUTOTUNING_TECHNIQUES WHERE NAME = '{TECHNIQUE}';"""
        ans = self.cursor.execute(query).fetchone()
        if ans != None:            
            return ans[0]
                
        query = f"""INSERT INTO AUTOTUNING_TECHNIQUES (NAME) VALUES ('{TECHNIQUE}');"""
        self.cursor.execute(query)
        self.db.commit()
        return self.cursor.lastrowid
    def RetrieveAutotuningTechID(self, NAME):
        NAME = NAME[0:32]
        query = f"""SELECT ID FROM AUTOTUNING_TECHNIQUES WHERE NAME = '{NAME}';"""
        ans = self.cursor.execute(query).fetchone()
        return ans[0] if ans != None else None
    def RetrieveAutotuningTech(self, ID):
        query = f"""SELECT NAME FROM AUTOTUNING_TECHNIQUES WHERE ID = {ID};"""
        ans = self.cursor.execute(query).fetchone()
        return ans[0] if ans != None else None
    def RemoveAutotuningTech(self, ID):
        query = f"""SELECT (ID) FROM OPTIMIZATIONS WHERE AUTOTUNING={ID};"""
        self.cursor.execute(query)
        children = self.cursor.fetchall()
        children = [child[0] for child in children]
        for child in children:
            self.RemoveAutotuningHist(child)

        query = f"""DELETE FROM AUTOTUNING_TECHNIQUES WHERE ID={ID};"""
        self.cursor.execute(query)
        self.db.commit()

    def InsertApproxTech(self, TECHNIQUE):
        query = f"""SELECT * FROM APPROXIMATION_TECHNIQUES WHERE NAME = '{TECHNIQUE}';"""
        ans = self.cursor.execute(query).fetchone()
        if ans != None:
            return ans[0]
                        
        query = f"""INSERT INTO APPROXIMATION_TECHNIQUES (NAME) VALUES ('{TECHNIQUE}');"""
        self.cursor.execute(query)
        self.db.commit()
        return self.cursor.lastrowid
    def RetrieveApproxTechID(self, NAME):
        NAME = NAME[0:32]
        query = f"""SELECT ID FROM APPROXIMATION_TECHNIQUES WHERE NAME = '{NAME}';"""
        ans = self.cursor.execute(query).fetchone()
        return ans[0] if ans != None else None
    def RetrieveApproxTech(self, ID):
        query = f"""SELECT NAME FROM APPROXIMATION_TECHNIQUES WHERE ID = {ID};"""
        ans = self.cursor.execute(query).fetchone()
        return ans[0] if ans != None else None
    def RemoveApproxTech(self, ID):
        query = f"""SELECT (ID) FROM OPTIMIZATIONS WHERE APPROXIMATION={ID};"""
        self.cursor.execute(query)
        children = self.cursor.fetchall()
        children = [child[0] for child in children]
        for child in children:
            self.RemoveAutotuningHist(child)

        query = f"""SELECT (ID) FROM APPROXIMATIONS WHERE TECHNIQUE={ID};"""
        self.cursor.execute(query)
        children = self.cursor.fetchall()
        children = [child[0] for child in children]
        for child in children:
            self.RemoveApproxHist(child)

        query = f"""SELECT (ID) FROM DATASETS WHERE ID={ID};"""
        self.cursor.execute(query)
        children = self.cursor.fetchall()
        children = [child[0] for child in children]
        for child in children:
            self.RemoveDataset(child)

        query = f"""DELETE FROM APPROXIMATION_TECHNIQUES WHERE ID={ID};"""
        self.cursor.execute(query)
        self.db.commit()

    def InsertAutotuningHist(self, NAME, PROGRAM, AUTOTUNING_TECHNIQUE, MACHINE, APPROXIMATION_TECHNIQUE, DATASET, historic):
        CheckString(NAME, 'NAME')
        
        if APPROXIMATION_TECHNIQUE == None:
            APPROXIMATION_TECHNIQUE = 0
        if DATASET == None:
            DATASET = 0
        query = f"""INSERT INTO OPTIMIZATIONS (NAME, PROGRAM, AUTOTUNING, MACHINE, APPROXIMATION, DATASET) VALUES ('{NAME}', {PROGRAM}, {AUTOTUNING_TECHNIQUE}, {MACHINE}, {APPROXIMATION_TECHNIQUE}, {DATASET});"""
        self.cursor.execute(query)
        self.db.commit()
        id = self.cursor.lastrowid

        path = f"""{self.database}db/optimizations/{self.RetrieveProgram(PROGRAM)[0]}/{self.RetrieveMachineData(MACHINE)['NAME']}/{self.RetrieveAutotuningTech(AUTOTUNING_TECHNIQUE)}/"""
        if APPROXIMATION_TECHNIQUE != 0:
            path = path + f"""{self.RetrieveApproxTech(APPROXIMATION_TECHNIQUE)}/{self.RetrieveDatasetData(DATASET)}/"""
        else:
            path = path + f"""NO_APPROXIMATION/"""
        Path(path).mkdir(parents=True, exist_ok=True)
        historic = pd.DataFrame(historic)
        historic.to_parquet(path+str(id)+'.parquet')
        return id
    def RetrieveAutotuningHist(self, ID):
        query = f"""SELECT * FROM OPTIMIZATIONS WHERE ID = {ID};"""
        ans = self.cursor.execute(query).fetchone()
        path = f"""{self.database}db/optimizations/{self.RetrieveProgram(ans[2])[0]}/{self.RetrieveMachineData(ans[4])['NAME']}/{self.RetrieveAutotuningTech(ans[3])}/"""
        if ans[5] != 0:
            path = path + f"""{self.RetrieveApproxTech(ans[5])}/{self.RetrieveDatasetData(ans[6])}/"""
        else:
            path = path + f"""NO_APPROXIMATION/"""
        path = path + str(ID)
        data = {
            'ID':               ans[0],
            'name':             ans[1],
            'program':          self.RetrieveProgram(ans[2])[1],
            'machine':          self.RetrieveMachineData(ans[4])['NAME'],
            'autotuning':       self.RetrieveAutotuningTech(ans[3]),
            'approximation':    self.RetrieveApproxTech(ans[5]) if ans[5] != 0 else 0,
            'dataset':          self.RetrieveDatasetData(ans[6]) if ans[5] != 0 else 0,
            'data':             pd.read_parquet(path+'.parquet')
        }
        return data
    def RetrieveAutotuningHistData(self, ID):
        query = f"""SELECT * FROM OPTIMIZATIONS WHERE ID = {ID};"""
        ans = self.cursor.execute(query).fetchone()
        path = f"""{self.database}db/optimizations/{self.RetrieveProgram(ans[2])[0]}/{self.RetrieveMachineData(ans[4])['NAME']}/{self.RetrieveAutotuningTech(ans[3])}/"""
        if ans[5] != 0:
            path = path + f"""{self.RetrieveApproxTech(ans[5])}/{self.RetrieveDatasetData(ans[6])}/"""
        else:
            path = path + f"""NO_APPROXIMATION/"""
        path = path + str(ID)
        return {
            'ID':               ans[0],
            'name':             ans[1],
            'program':          self.RetrieveProgram(ans[2])[0],
            'machine':          self.RetrieveMachineData(ans[4])['NAME'],
            'autotuning':       self.RetrieveAutotuningTech(ans[3]),
            'approximation':    self.RetrieveApproxTech(ans[5]) if ans[5] != 0 else 0,
            'dataset':          self.RetrieveDatasetData(ans[6]) if ans[5] != 0 else 0,
            'data':             path+'.parquet'
            }
    def RetrieveAutotuningHistID(self, NAME):
            NAME = NAME[0:32]
            query = f"""SELECT ID FROM OPTIMIZATIONS WHERE NAME = '{NAME}';"""
            ans = self.cursor.execute(query).fetchone()
            return ans[0] if ans != None else None
    def RetrieveProgramAutotuning(self, PROGRAM):
        query = f"""
            SELECT * FROM OPTIMIZATIONS WHERE (PROGRAM={PROGRAM});
        """
        ans = self.cursor.execute(query).fetchall()
        return ans
    def RemoveAutotuningHist(self, ID):
        self.RemoveAutotuningPerf(ID)

        query = f"""SELECT * FROM OPTIMIZATIONS WHERE ID = {ID};"""
        ans = self.cursor.execute(query).fetchone()
        
        query = f"""DELETE FROM OPTIMIZATIONS WHERE ID={ID};"""
        self.cursor.execute(query)
        self.db.commit()
        
        path = []
        path.append(f'{self.database}db/optimizations/')
        path.append(f"""{self.RetrieveProgram(ans[2])[0]}/""")
        path.append(f"""{self.RetrieveMachineData(ans[4])['NAME']}/""")
        path.append(f"""{self.RetrieveAutotuningTech(ans[3])}/""")
        if ans[5] != 0:
            path.append(f"""{self.RetrieveApproxTech(ans[5])}/""")
            path.append(f"""{self.RetrieveDatasetData(ans[6])}/""")
        else:
            path.append(f"""NO_APPROXIMATION/""")
        path.append(str(ans[0])+'.parquet')
        os.remove(''.join(path))
        path.pop()
        while len(path) > 0:
            if len(os.listdir(''.join(path))) > 0:
                break
            else:
                os.rmdir(''.join(path))
            path.pop()

    def InsertDataset(self, NAME, GENERATOR, PROGRAM, MACHINE, data):
        query = f"""INSERT INTO DATASETS (NAME, GENERATOR, PROGRAM, MACHINE) VALUES ('{NAME}', '{GENERATOR}', '{PROGRAM}', '{MACHINE}');"""
        self.cursor.execute(query)
        self.db.commit()
        id = self.cursor.lastrowid
        path = f"""{self.database}db/datasets/{self.RetrieveProgram(PROGRAM)[0]}/{self.RetrieveMachineData(MACHINE)['NAME']}/{self.RetrieveDatasetGenerator(GENERATOR)}/"""
        Path(path).mkdir(parents=True, exist_ok=True)

        dataset = pd.DataFrame(data)
        dataset.to_parquet(path+f'{NAME}'+'.parquet')
        return id
    def RetrieveDataset(self, ID):
        query = f"""SELECT * FROM DATASETS WHERE ID = {ID};"""
        ans = self.cursor.execute(query).fetchone()
        path = f"""{self.database}db/datasets/{self.RetrieveProgram(ans[4])[0]}/{self.RetrieveMachineData(ans[3])['NAME']}/{self.RetrieveDatasetGenerator(ans[2])}/"""
        dataframe = pd.read_parquet(path+f'{ans[1]}' + '.parquet')
        return dataframe
    def RetrieveDatasetData(self, ID):
        query = f"""SELECT * FROM DATASETS WHERE ID = {ID};"""
        ans = self.cursor.execute(query).fetchone()
        return ans
    def RetrieveDatasetID(self, NAME):
        query = f"""SELECT ID FROM DATASETS WHERE NAME = '{NAME}';"""
        ans = self.cursor.execute(query).fetchone()
        return ans[0] if ans != None else None
    def RemoveDataset(self, ID):
        if ID == None:
            return
        query = f"""SELECT (ID) FROM APPROXIMATIONS WHERE TRAINING_DATASET={ID};"""
        self.cursor.execute(query)
        children = self.cursor.fetchall()
        children = [child[0] for child in children]
        for child in children:
            self.RemoveApproxHist(child)

        query = f"""SELECT (ID) FROM APPROXIMATIONS WHERE TESTING_DATASET={ID};"""
        self.cursor.execute(query)
        children = self.cursor.fetchall()
        children = [child[0] for child in children]
        for child in children:
            self.RemoveApproxHist(child)


        query = f"""SELECT * FROM DATASETS WHERE ID = {ID};"""
        ans = self.cursor.execute(query).fetchone()
                        
        query = f"""DELETE FROM DATASETS WHERE ID={ID};"""
        self.cursor.execute(query)
        self.db.commit()
        path = []
        path.append(f'{self.database}db/datasets/')
        path.append(f"""{self.RetrieveProgram(ans[2])[0]}/""")
        path.append(f"""{self.RetrieveMachineData(ans[3])['NAME']}/""")
        path.append(f"""{ans[1]}/""")
        path.append(f"""{ans[0]}.parquet""")
        os.remove(''.join(path))
        path.pop()
        while len(path) > 0:
            if len(os.listdir(''.join(path))) > 0:
                break
            else:
                os.rmdir(''.join(path))
            path.pop()

    def InsertApproxHist(self, NAME, PROGRAM, TRAINING_DATASET, TESTING_DATASET, APPROXIMATION_TECHNIQUE, training_values, testing_history):
        query = f"""INSERT INTO APPROXIMATIONS (NAME, PROGRAM, TRAINING_DATASET, TESTING_DATASET, TECHNIQUE, TRAINING_TIME, TRAINING_ENERGY, TRAINING_TEMPERATURE, TRAINING_MEMORY) VALUES ('{NAME}', {PROGRAM}, {TRAINING_DATASET}, {TESTING_DATASET}, {APPROXIMATION_TECHNIQUE}, {training_values[0]}, {training_values[1]}, {training_values[2]}, {training_values[3]});"""
        self.cursor.execute(query)
        self.db.commit()
        id = self.cursor.lastrowid

        path = f"""{self.database}db/approximations/{self.RetrieveProgram(PROGRAM)[0]}/{self.RetrieveDatasetData(TRAINING_DATASET)[1]}/{self.RetrieveDatasetData(TESTING_DATASET)[1]}/{self.RetrieveApproxTech(APPROXIMATION_TECHNIQUE)}/"""
        Path(path).mkdir(parents=True, exist_ok=True)
        histories= pd.DataFrame(testing_history)        
        histories.to_parquet(path+str(id)+'.parquet')
        return id
    def RetrieveApproxHist(self, ID):
        query = f"""SELECT * FROM APPROXIMATIONS WHERE ID = {ID};"""
        ans = self.cursor.execute(query).fetchone()
        path = f"""{self.database}db/approximations/{self.RetrieveProgram(ans[2])[0]}/{self.RetrieveDatasetData(ans[3])[1]}/{self.RetrieveDatasetData(ans[4])[1]}/{self.RetrieveApproxTech(ans[5])}/{ans[0]}"""
        dataframe = pd.read_parquet(path+'.parquet')
        return dataframe
    def RetrieveApproxHistData(self, ID):
        query = f"""SELECT * FROM APPROXIMATIONS WHERE ID = {ID};"""
        ans = self.cursor.execute(query).fetchone()
        return ans
    def RetrieveProgramApproxHist(self, PROGRAM):
        query = f"""SELECT * FROM APPROXIMATIONS WHERE (PROGRAM={PROGRAM});"""
        ans = self.cursor.execute(query).fetchall()
        return ans
    def RetrieveApproxHistID(self, NAME):
        query = f"""SELECT ID FROM APPROXIMATIONS WHERE NAME = '{NAME}';"""
        ans = self.cursor.execute(query).fetchone()
        return ans[0] if ans != None else None
    def RemoveApproxHist(self, ID):
        self.RemoveApproxPrec(ID)
        
        query = f"""SELECT * FROM APPROXIMATIONS WHERE ID = {ID};"""
        ans = self.cursor.execute(query).fetchone()
                
        query = f"""DELETE FROM APPROXIMATIONS WHERE ID={ID};"""
        self.cursor.execute(query)
        self.db.commit()

        path = []
        path.append(f'{self.database}db/approximations/')
        path.append(f"""{self.RetrieveProgram(ans[1])[0]}/""")
        path.append(f"""{self.RetrieveDatasetData(ans[2])}/""")
        path.append(f"""{self.RetrieveApproxTech(ans[3])}/""")
        path.append(f"""{ans[0]}.parquet""")
        os.remove(''.join(path))
        path.pop()
        while len(path) > 0:
            if len(os.listdir(''.join(path))) > 0:
                break
            else:
                os.rmdir(''.join(path))
            path.pop()

    def InsertApproxPrec(self, APPROXIMATION_HISTORY, data):
        query = f"""SELECT * FROM APPROXIMATION_METRICS WHERE APPROXIMATION={APPROXIMATION_HISTORY};"""
        ans = self.cursor.execute(query).fetchone()
        if ans != None:
            query = f"""UPDATE APPROXIMATION_METRICS SET TEMPORARY={data} WHERE APPROXIMATION={APPROXIMATION_HISTORY};"""
            self.cursor.execute(query)
        else:
            query = f"""INSERT INTO APPROXIMATION_METRICS (APPROXIMATION, TEMPORARY) VALUES ({APPROXIMATION_HISTORY}, {data});"""
            self.cursor.execute(query)
        self.db.commit()
        return self.cursor.lastrowid
    def RetrieveApproxPrec(self, ID):
        query = f"""SELECT * FROM APPROXIMATION_METRICS WHERE APPROXIMATION = {ID};"""
        ans = self.cursor.execute(query).fetchone()
        return ans[1]
    def RemoveApproxPrec(self, ID):
        query = f"""DELETE FROM APPROXIMATION_METRICS WHERE APPROXIMATION={ID};"""
        self.cursor.execute(query)
        self.db.commit()

    def InsertAutotuningPerf(self, AUTOTUNINGHISTORY, data):
        query = f"""SELECT * FROM OPTIMIZATION_PERFORMANCE WHERE OPTIMIZATION={AUTOTUNINGHISTORY};"""
        ans = self.cursor.execute(query).fetchone()        
        if ans != None:
            query = f"""UPDATE OPTIMIZATION_PERFORMANCE SET TEMPORARY={data} WHERE OPTIMIZATION={AUTOTUNINGHISTORY};"""
            self.cursor.execute(query)
        else:
            query = f"""INSERT INTO OPTIMIZATION_PERFORMANCE (OPTIMIZATION, TEMPORARY) VALUES ({AUTOTUNINGHISTORY}, {data});"""
            self.cursor.execute(query)
        self.db.commit()
        return self.cursor.lastrowid
    def RetrieveAutotuningPerf(self, ID):       #Retrieve Performance with specified ID
        query = f"""SELECT * FROM OPTIMIZATION_PERFORMANCE WHERE OPTIMIZATION={ID};"""
        ans = self.cursor.execute(query).fetchone()
        return ans[1]
    def RemoveAutotuningPerf(self, ID):
        query = f"""DELETE FROM OPTIMIZATION_PERFORMANCE WHERE OPTIMIZATION={ID};"""
        self.cursor.execute(query)
        self.db.commit()