import os
from pathlib import Path
import tkinter as tk
from tkinter.filedialog import askopenfilename, askdirectory
from typing import get_type_hints
import zipfile

from PySide6.QtCore import *
from PySide6.QtGui import *
from PySide6.QtWidgets import QApplication, QMainWindow, QLabel, QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QTableWidget, QTableWidgetItem, QHeaderView, QMenuBar, QLineEdit, QPushButton, QComboBox, QGraphicsScene, QGraphicsView, QGraphicsLineItem, QGraphicsItemGroup, QGraphicsSimpleTextItem, QGraphicsRectItem, QFrame, QSpacerItem, QSizePolicy, QPlainTextEdit, QToolBar

from approximation_analyser import ApproximationAnalyser
from approximation_recorder import ApproximatorRecorder, LoadApproximator
from autotuning_analyser import AutotuningAnalyser
from autotuning_recorder import OptimizationRecorder, LoadOptimizer
from DatabaseManager import DatabaseManager, CheckString, GetMachine
from dataset_manager import DatasetManager, LoadSampler
from function_loader import LoadFunctions

tk.Tk().withdraw()

machine_columns = ['ID', 'NAME', 'OS', 'RELEASE', 'VERSION', 'PROCESSOR_ARCHITECTURE1', 'PROCESSOR_ARCHITECTURE2', 'INSTRUCTION_SET', 'CPU_CORES', 'MEMORY', 'NIC0', 'NIC1', 'NIC2', 'NIC3', 'NIC4']
program_columns = ['ID', 'NAME']
dataset_generator_columns = ['ID', 'NAME']
dataset_columns = ['ID', 'NAME', 'GENERATOR', 'MACHINE', 'PROGRAM']
app_tec_columns = ['ID', 'NAME']
approxi_columns = ['ID', 'NAME', 'PROGRAM', 'TRAINING_DATASET', 'TESTING_DATASET', 'TECHNIQUE', 'TRAINING_TIME', 'TRAINING_ENERGY', 'TRAINING_TEMPERATURE', 'TRAINING_MEMORY']
aut_tec_columns = ['ID', 'NAME']
autotun_columns = ['ID', 'PROGRAM', 'AUTOTUNING', 'MACHINE', 'APPROXIMATION', 'DATASET']
tables = {
    'MACHINES': machine_columns,
    'PROGRAMS': program_columns,
    'DATASET_GENERATOR': dataset_generator_columns,
    'DATASETS': dataset_columns,
    'APPROXIMATION_TECHNIQUES': app_tec_columns,
    'APPROXIMATIONS': approxi_columns,
    'AUTOTUNING_TECHNIQUES': aut_tec_columns,
    'OPTIMIZATIONS': autotun_columns
}
tables_parents = {
    'MACHINES':                 None,
    'PROGRAMS':                 None,
    'DATASET_GENERATOR':        None,
    'DATASETS':                 {'DATASET_GENERATOR': 2, 'MACHINES': 3, 'PROGRAMS': 4},
    'APPROXIMATION_TECHNIQUES': None,
    'APPROXIMATIONS':           {'PROGRAMS': 2, 'DATASETS': [3, 4], 'APPROXIMATION_TECHNIQUES': 5},
    'APPROXIMATION_METRICS':    {'APPROXIMATIONS': 0},
    'AUTOTUNING_TECHNIQUES':    None,
    'OPTIMIZATIONS':            {'PROGRAMS': 2, 'AUTOTUNING_TECHNIQUES': 3, 'MACHINES': 4, 'APPROXIMATION_TECHNIQUES': 5, 'DATASETS': 6},
    'OPTIMIZATION_PERFORMANCE': {'OPTIMIZATIONS': 0}
}
tables_children = {
    'MACHINES':                 {'DATASETS': 'MACHINE', 'OPTIMIZATIONS': 'MACHINE'},
    'PROGRAMS':                 {'DATASETS': 'PROGRAM', 'APPROXIMATIONS': 'PROGRAM', 'OPTIMIZATIONS': 'PROGRAM'},
    'DATASET_GENERATOR':        {'DATASETS': 'GENERATOR'},
    'DATASETS':                 {'APPROXIMATIONS': ['TRAINING_DATASET', 'TESTING_DATASET'], 'OPTIMIZATIONS': 'DATASET'},
    'APPROXIMATION_TECHNIQUES': {'APPROXIMATIONS': 'TECHNIQUE', 'OPTIMIZATIONS': 'APPROXIMATION'},
    'APPROXIMATIONS':           {'APPROXIMATION_METRICS': 'APPROXIMATION'},
    'APPROXIMATION_METRICS':    None,
    'AUTOTUNING_TECHNIQUES':    {'OPTIMIZATIONS': 'AUTOTUNING'},
    'OPTIMIZATIONS':            {'OPTIMIZATION_PERFORMANCE': 'OPTIMIZATION'},
    'OPTIMIZATION_PERFORMANCE': None
}

tables_colors = {
    'MACHINES': QColor('#ADD8E6'),
    'PROGRAMS': QColor('#90EE90'),
    'DATASET_GENERATOR': QColor('#FFB6C1'),
    'DATASETS': QColor('#FFA500'),
    'APPROXIMATION_TECHNIQUES': QColor('#87CEEB'),
    'APPROXIMATIONS': QColor('#FF69B4'),
    'AUTOTUNING_TECHNIQUES': QColor('#9370DB'),
    'OPTIMIZATIONS': QColor('#FFD700')
}

class application(QMainWindow):
    def __init__(self):
        super().__init__()
        self.db = DatabaseManager('default')
        if self.db.IsEmpty():
            self.load_initial_database()
        self.setWindowTitle(f'Autotuning Framework')

        main_container = QWidget()
        self.setCentralWidget(main_container)

        layout = QVBoxLayout(main_container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        menu = QMenuBar()
        self.setMenuBar(menu)
        menu.setAutoFillBackground(True)
        menu.setStyleSheet('background-color: #808080')

        open_menu = menu.addMenu('Open')
        open_new = open_menu.addAction('Create new')
        open_new.triggered.connect(self.test_open_new)
        open_menu.addSeparator()
        open_search = open_menu.addAction('Search')
        open_search.triggered.connect(self.open_search)
        open_menu.addSeparator()
        open_default = open_menu.addAction('default')
        open_default.triggered.connect(lambda: setattr(self, 'db', DatabaseManager('default')))
        menu.addSeparator()

        export_menu = menu.addAction('Export')
        export_menu.triggered.connect(self.export)
        menu.addSeparator()

        data_menu = menu.addMenu('View')
        program_view_menu = data_menu.addAction('Programs')
        program_view_menu.triggered.connect(lambda: self.view_data('PROGRAMS'))
        data_menu.addSeparator()
        machine_view_menu = data_menu.addAction('Machines')
        machine_view_menu.triggered.connect(lambda: self.view_data('MACHINES'))
        data_menu.addSeparator()
        training_view_menu = data_menu.addAction('Dataset generators')
        training_view_menu.triggered.connect(lambda: self.view_data('DATASET_GENERATOR'))
        data_menu.addSeparator()
        training_view_menu = data_menu.addAction('Datasets')
        training_view_menu.triggered.connect(lambda: self.view_data('DATASETS'))
        data_menu.addSeparator()
        approximation_view_menu = data_menu.addAction('Approximation techniques')
        approximation_view_menu.triggered.connect(lambda: self.view_data('APPROXIMATION_TECHNIQUES'))
        data_menu.addSeparator()
        approximations_view_menu = data_menu.addAction('Approximations')
        approximations_view_menu.triggered.connect(lambda: self.view_data('APPROXIMATIONS'))
        data_menu.addSeparator()
        autotuning_view_menu = data_menu.addAction('Autotuning techniques')
        autotuning_view_menu.triggered.connect(lambda: self.view_data('AUTOTUNING_TECHNIQUES'))
        data_menu.addSeparator()
        optimizations_view_menu = data_menu.addAction('Optimizations')
        optimizations_view_menu.triggered.connect(lambda: self.view_data('OPTIMIZATIONS'))

        add_menu = menu.addMenu('Add')
        program_add_menu = add_menu.addAction('Program')
        program_add_menu.triggered.connect(self.insert_program)
        add_menu.addSeparator()
        machine_add_menu = add_menu.addAction('Machine')
        machine_add_menu.triggered.connect(self.insert_machine)
        add_menu.addSeparator()
        dataset_add_menu = add_menu.addAction('Dataset generator')
        dataset_add_menu.triggered.connect(self.insert_dataset_generator)
        add_menu.addSeparator()
        approximation_add_menu = add_menu.addAction('Approximation technique')
        approximation_add_menu.triggered.connect(self.insert_approximation_technique)
        add_menu.addSeparator()
        autotuning_add_menu = add_menu.addAction('Autotuning technique')
        autotuning_add_menu.triggered.connect(self.insert_autotuning_technique)

        exe_menu = menu.addMenu('Execute')
        dataset_execute_menu = exe_menu.addAction('Dataset generator')
        dataset_execute_menu.triggered.connect(self.execute_dataset_generator)
        exe_menu.addSeparator()
        approximation_execute_menu = exe_menu.addAction('Approximation technique')
        approximation_execute_menu.triggered.connect(self.execute_approximation_technique)
        exe_menu.addSeparator()
        autotuning_execute_menu = exe_menu.addAction('Autotuning technique')
        autotuning_execute_menu.triggered.connect(self.execute_autotuning_technique)

        rem_menu = menu.addAction('Remove')
        rem_menu.triggered.connect(self.remove)

        help_menu = menu.addAction('Help')
        help_menu.triggered.connect(self.help)


        middle_container = QGroupBox()
        middle_container.setAutoFillBackground(True)
        middle_container.setStyleSheet('background-color: #FFFFFF')
        layout.addWidget(middle_container, stretch=27.5)
        middle_layout = QHBoxLayout(middle_container)
        middle_layout.setContentsMargins(0, 0, 0, 0)
        middle_layout.setSpacing(0)

        self.table_list = QTableWidget()
        self.table_list.doubleClicked.connect(self.select_entry)
        self.table_list.setAutoFillBackground(True)
        self.table_list.setStyleSheet('background-color: #F5F5F5')
        self.table_list.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_list.verticalHeader().setVisible(False)
        middle_layout.addWidget(self.table_list, stretch=1)
        self.view_data('PROGRAMS')

        self.relational_diagram = QGraphicsScene(-1000, -1000, 2000, 2000, parent=middle_container)
        self.relational_view = QGraphicsView(self.relational_diagram)
        middle_layout.addWidget(self.relational_view, stretch=4.5)

        self.lower_container = QGroupBox()
        self.lower_container.setAutoFillBackground(True)
        layout.addWidget(self.lower_container, stretch=12.5)
        self.lower_layout = QHBoxLayout(self.lower_container)
        self.lower_layout.setContentsMargins(0, 0, 0, 0)

        self.entry_data = QWidget(self.lower_container)
        self.lower_layout.addWidget(self.entry_data)

        self.view_timer = QTimer(self)
        self.view_timer.timeout.connect(self.update)
        self.view_timer.start(1000)
        self.viewing_relations = None

        self.setWindowState(Qt.WindowMaximized)
        self.show()

        self.viewing_functions = {
            'MACHINES': self.view_machine,
            'PROGRAMS': self.view_text_edit,
            'DATASET_GENERATOR': self.view_text_edit,
            'DATASETS': self.view_dataset,
            'APPROXIMATION_TECHNIQUES': self.view_text_edit,
            'APPROXIMATIONS': self.view_approximation,
            'AUTOTUNING_TECHNIQUES': self.view_text_edit,
            'OPTIMIZATIONS': self.view_optimization
        }

    def update(self):
        self.view_data(self.viewing)
        if self.viewing_relations != None:
            self.show_relations(self.viewing_relations)
    def load_initial_database(self):
        database_name = self.db.name
        del self.db
        with zipfile.ZipFile('initialdatabase.zip') as initial_file:
            initial_file.extractall()
        os.remove(f'database/{database_name}')
        os.rename('initial', f'database/{database_name}')
        os.rename('initialdb', f'database/{database_name}db')
        self.db = DatabaseManager(database_name)
    def test_open_new(self):
        self.connected_window_open = QWidget()
        self.floating_laytout_open = QVBoxLayout(self.connected_window_open)
        container = QGroupBox()
        self.floating_laytout_open.addWidget(container)
        container_layout = QHBoxLayout(container)
        text = QLabel('Insert database name:')
        container_layout.addWidget(text, stretch=3)
        text_insert = QLineEdit()
        container_layout.addWidget(text_insert, stretch=5)
        confirm = QPushButton('Confirm')
        confirm.clicked.connect(self.create_new_database)
        container_layout.addWidget(confirm, stretch=2)
        self.alert = False
        self.connected_window_open.setWindowTitle('Create new database')
        self.connected_window_open.setFixedSize(800, 450)
        self.connected_window_open.show()
    def create_new_database(self):
        name = self.floating_laytout_open.itemAt(0).widget().layout().itemAt(1).widget().text()
        try:
            self.db = DatabaseManager(name)
            if self.db.IsEmpty():
                self.load_initial_database()
            self.connected_window_open.close()
        except CheckString as e:
            if not self.alert:
                self.alert = True
                self.floating_laytout_open.addWidget(QLabel(f'Invalid database\nDatabase name must be alphanumeric with up to 32 characters'))
    def open_search(self):
        file = askopenfilename()
        pos = len(file)-1
        while pos > 0:
            if file[pos] != '/':
                pos = pos - 1
                continue
            self.db_path = file[0:pos+1]
            self.db_file = file[pos+1:-1] + file[-1]
            break
        self.db = DatabaseManager(self.db_file)
        if self.db.IsEmpty():
            self.load_initial_database()
    def export(self):
        new_location = askdirectory()
        if not new_location:
            return

        database_directory = Path('database')
        source = database_directory / self.db.name
        auxiliary_directory = database_directory / f'{self.db.name}db'
        destination = Path(new_location) / f'{self.db.name}.zip'

        with zipfile.ZipFile(destination, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            archive.write(source, arcname=self.db.name)

            if auxiliary_directory.is_dir():
                for file in auxiliary_directory.rglob('*'):
                    if file.is_file():
                        archive.write(file, arcname=file.relative_to(database_directory))
    def view_data(self, table):
        self.viewing = table
        aux = self.db.GetAll(table)
        self.table_list.setRowCount(0)
        self.table_list.setRowCount(len(aux))
        self.table_list.setColumnCount(0)
        self.table_list.setColumnCount(len(tables[table]))
        self.table_list.setHorizontalHeaderLabels(tables[table])
        for entry in range(len(aux)):
            for i in range(len(tables[table])):
                self.table_list.setItem(entry, i, QTableWidgetItem(str(aux[entry][i])))
    def insert_program(self):
        self.connected_window_add_program = QWidget()
        self.floating_laytout_add_program = QVBoxLayout(self.connected_window_add_program)
        container = QGroupBox()
        self.floating_laytout_add_program.addWidget(container)
        container_layout = QHBoxLayout(container)

        name = QWidget(container)
        name_layout = QVBoxLayout(name)
        name_layout.addWidget(QLabel('Name:'))
        self.inp_ins_program_name = QLineEdit()
        name_layout.addWidget(self.inp_ins_program_name)
        container_layout.addWidget(name, stretch=5)

        dimensions = QWidget(container)
        dimensions_layout = QVBoxLayout(dimensions)
        dimensions_layout.addWidget(QLabel('Dimensions:'))
        self.inp_ins_program_dimensions = QLineEdit()
        dimensions_layout.addWidget(self.inp_ins_program_dimensions)
        container_layout.addWidget(dimensions, stretch=5)
        confirm = QPushButton('Confirm')
        confirm.clicked.connect(self.create_new_program)
        container_layout.addWidget(confirm, stretch=2)
        self.alert_add_program = QLabel('')
        self.floating_laytout_add_program.addWidget(self.alert_add_program)
        self.connected_window_add_program.setWindowTitle('Add Program')
        self.connected_window_add_program.setFixedSize(800, 450)
        self.connected_window_add_program.show()
    def create_new_program(self):
        try:
            name = self.inp_ins_program_name.text()
            CheckString(name, 'PROGRAM')
            program = self.db.RetrieveProgramID(name)
            if program != None:
                raise Exception('already exists')
            dimensions = self.inp_ins_program_dimensions.text()
            if not dimensions.isdecimal():
                raise Exception('dimensions must be an integer')
            if int(dimensions) <= 0:
                raise Exception('dimensions must be greater than 0')
            self.alert_add_program.setText('')
            program = self.db.InsertProgram(name, dimensions)
            path = f"""database/{self.db.name}db/programs/"""
            Path(path).mkdir(parents=True, exist_ok=True)
            with open(f'database/{self.db.name}db/programs/{name}.py', 'w') as file:
                file.write(f"""def {name}(x):\n    pass""")
        except Exception as e:
            if str(e) == 'already exists':
                self.alert_add_program.setText('This program already exists')
                return
            if str(e)[0] == 'P':            
                self.alert_add_program.setText('Invalid name\nNames must be alphanumeric with up to 32 characters')
                return
            if str(e) == 'dimensions must be an integer':
                self.alert_add_program.setText('Dimensions must be an integer')
                return
            if str(e) == 'dimensions must be greater than 0':
                self.alert_add_program.setText('Dimensions must be greater than 0')
                return
    def insert_machine(self):
        self.connected_window_add_machine = QWidget()
        self.floating_laytout_add_machine = QVBoxLayout(self.connected_window_add_machine)
        container = QGroupBox()
        self.floating_laytout_add_machine.addWidget(container)
        container_layout = QHBoxLayout(container)

        name = QWidget(container)
        name_layout = QVBoxLayout(name)
        name_layout.addWidget(QLabel('Name:'))
        self.inp_ins_machine_name = QLineEdit()
        name_layout.addWidget(self.inp_ins_machine_name)
        container_layout.addWidget(name, stretch=5)
        confirm = QPushButton('Confirm')
        confirm.clicked.connect(self.create_new_machine)
        container_layout.addWidget(confirm, stretch=2)
        self.alert_add_machine = QLabel('')
        self.floating_laytout_add_machine.addWidget(self.alert_add_machine)
        self.connected_window_add_machine.setWindowTitle('Add Program')
        self.connected_window_add_machine.setFixedSize(800, 450)
        self.connected_window_add_machine.show()
    def create_new_machine(self):
        try:
            name = self.inp_ins_machine_name.text()
            CheckString(name, 'MACHINE')
            machine = self.db.RetrieveMachineID(name)
            if machine != None:
                raise Exception('already exists')
            self.alert_add_machine.setText('')
            self.db.InsertMachine(GetMachine(name))
        except Exception as e:
            if str(e) == 'already exists':
                self.alert_add_machine.setText('This machine already exists')
                return
            if str(e)[0] == 'M':            
                self.alert_add_machine.setText('Invalid name\nNames must be alphanumeric with up to 32 characters')
                return
    def insert_dataset_generator(self):
        self.connected_window_add_dataset = QWidget()
        self.floating_laytout_add_dataset = QVBoxLayout(self.connected_window_add_dataset)
        container = QGroupBox()
        self.floating_laytout_add_dataset.addWidget(container)
        container_layout = QHBoxLayout(container)
        text = QLabel('Insert dataset generator name:')
        container_layout.addWidget(text, stretch=3)
        text_insert = QLineEdit()
        container_layout.addWidget(text_insert, stretch=5)
        confirm = QPushButton('Confirm')
        confirm.clicked.connect(self.create_new_dataset_generator)
        container_layout.addWidget(confirm, stretch=2)
        self.alert_add_dataset_generator = QLabel('')
        self.floating_laytout_add_dataset.addWidget(self.alert_add_dataset_generator)
        self.connected_window_add_dataset.setWindowTitle('Add Dataset Generator')
        self.connected_window_add_dataset.setFixedSize(800, 450)
        self.connected_window_add_dataset.show()
    def create_new_dataset_generator(self):
        name = self.floating_laytout_add_dataset.itemAt(0).widget().layout().itemAt(1).widget().text()
        try:
            CheckString(name, 'DATASETS')
            dataset_generator = self.db.RetrieveDatasetGeneratorID(name)
            if dataset_generator != None:
                raise Exception('already exists')
            self.alert_add_dataset_generator.setText('')
            dataset_generator = self.db.InsertDatasetGenerator(name)
            path = f"""database/{self.db.name}db/dataset_generators/"""
            Path(path).mkdir(parents=True, exist_ok=True)
            with open(f'database/{self.db.name}db/dataset_generators/{name}.py', 'w') as file:
                file.write(f"""class {name}:\n    def generate(self, points, dimensions):\n        pass""")
        except Exception as e:
            if str(e) == 'already exists':
                self.alert_add_dataset_generator.setText('This dataset generator already exists')
            if str(e)[0] == 'D':            
                self.alert_add_dataset_generator.setText(f'Invalid name\nNames must be alphanumeric with up to 32 characters')
    def insert_approximation_technique(self):
        self.connected_window_add_approximation_technique = QWidget()
        self.floating_laytout_add_approximation_technique = QVBoxLayout(self.connected_window_add_approximation_technique)
        container = QGroupBox()
        self.floating_laytout_add_approximation_technique.addWidget(container)
        container_layout = QHBoxLayout(container)
        text = QLabel('Insert approximation technique name:')
        container_layout.addWidget(text, stretch=3)
        text_insert = QLineEdit()
        container_layout.addWidget(text_insert, stretch=5)
        confirm = QPushButton('Confirm')
        confirm.clicked.connect(self.create_new_approximation_technique)
        container_layout.addWidget(confirm, stretch=2)
        self.alert_add_approximation_technique = QLabel('')
        self.floating_laytout_add_approximation_technique.addWidget(self.alert_add_approximation_technique)
        self.connected_window_add_approximation_technique.setWindowTitle('Add Approximation Technique')
        self.connected_window_add_approximation_technique.setFixedSize(800, 450)
        self.connected_window_add_approximation_technique.show()
    def create_new_approximation_technique(self):
        name = self.floating_laytout_add_approximation_technique.itemAt(0).widget().layout().itemAt(1).widget().text()
        try:
            CheckString(name, 'APPROXIMATION_TECHNIQUES')
            program = self.db.RetrieveApproxTechID(name)
            if program != None:
                raise Exception('already exists')
            self.alert_add_approximation_technique.setText('')
            program = self.db.InsertApproxTech(name)            
            path = f"""database/{self.db.name}db/approximation_techniques/"""
            Path(path).mkdir(parents=True, exist_ok=True)
            with open(f'database/{self.db.name}db/approximation_techniques/{name}.py', 'w') as file:
                    file.write(f"""from approximation_recorder import Approximator\n\nclass {name}(Approximator):\n    def Train(self, input, output):\n        pass\n    def Approximate(self, x):\n        pass\n    def Initialization(self):\n        pass""")
        except Exception as e:
            if str(e) == 'already exists':
                self.alert_add_approximation_technique.setText('This approximation technique already exists')
            if str(e)[0] == 'A':            
                self.alert_add_approximation_technique.setText(f'Invalid name\nNames must be alphanumeric with up to 32 characters')
    def insert_autotuning_technique(self):
        self.connected_window_add_autotuning_technique = QWidget()
        self.floating_laytout_add_autotuning_technique = QVBoxLayout(self.connected_window_add_autotuning_technique)
        container = QGroupBox()
        self.floating_laytout_add_autotuning_technique.addWidget(container)
        container_layout = QHBoxLayout(container)
        text = QLabel('Insert autotuning technique name:')
        container_layout.addWidget(text, stretch=3)
        text_insert = QLineEdit()
        container_layout.addWidget(text_insert, stretch=5)
        confirm = QPushButton('Confirm')
        confirm.clicked.connect(self.create_new_autotuning_technique)
        container_layout.addWidget(confirm, stretch=2)
        self.alert_add_autotuning_technique = QLabel('')
        self.floating_laytout_add_autotuning_technique.addWidget(self.alert_add_autotuning_technique)
        self.connected_window_add_autotuning_technique.setWindowTitle('Add Autotuning Technique')
        self.connected_window_add_autotuning_technique.setFixedSize(800, 450)
        self.connected_window_add_autotuning_technique.show()
    def create_new_autotuning_technique(self):
        name = self.floating_laytout_add_autotuning_technique.itemAt(0).widget().layout().itemAt(1).widget().text()
        try:
            CheckString(name, 'AUTOTUNING_TECHNIQUES')
            program = self.db.RetrieveAutotuningTechID(name)
            if program != None:
                raise Exception('already exists')
            self.alert_add_autotuning_technique.setText('')
            program = self.db.InsertAutotuningTech(name)            
            path = f"""database/{self.db.name}db/autotuning_techniques/"""
            Path(path).mkdir(parents=True, exist_ok=True)
            with open(f'database/{self.db.name}db/autotuning_techniques/{name}.py', 'w') as file:
                file.write(f"""from autotuning_recorder import Optimizer\n\nclass {name}(Optimizer):\n    def Optimize(self):\n        pass\n    def SetObjectiveFunction(self, function, dimensions):\n        pass\n    def Initialization(self):\n        pass""")
        except Exception as e:
            if str(e) == 'already exists':
                self.alert_add_autotuning_technique.setText('This program already exists')
            if str(e)[0] == 'A':            
                self.alert_add_autotuning_technique.setText(f'Invalid name\nNames must be alphanumeric with up to 32 characters')
    def execute_dataset_generator(self):
        self.con_win_exe_dataset_generator = QWidget()
        self.flo_lay_exe_dataset_generator = QVBoxLayout(self.con_win_exe_dataset_generator)
        container = QGroupBox()
        self.flo_lay_exe_dataset_generator.addWidget(container)
        container_layout = QHBoxLayout(container)

        relations = QWidget(container)
        relations_container = QVBoxLayout(relations)
        relations_container.addWidget(QLabel('Dataset Generator:'))
        self.input_exe_dataset_rel_dataset_generator = QLineEdit()
        self.input_exe_dataset_rel_dataset_generator.textEdited.connect(self.exe_dataset_edited)
        relations_container.addWidget(self.input_exe_dataset_rel_dataset_generator)
        relations_container.addWidget(QLabel('Program:'))
        self.input_exe_dataset_rel_program = QLineEdit()
        relations_container.addWidget(self.input_exe_dataset_rel_program)
        relations_container.addWidget(QLabel('Machine:'))
        self.input_exe_dataset_rel_machine = QLineEdit()
        relations_container.addWidget(self.input_exe_dataset_rel_machine)
        container_layout.addWidget(relations, stretch=5)

        name = QWidget(container)
        name_container = QVBoxLayout(name)
        name_container.addWidget(QLabel('Dataset name:'))
        self.input_exe_dataset_name = QLineEdit()
        name_container.addWidget(self.input_exe_dataset_name)
        container_layout.addWidget(name, stretch=5)

        points = QWidget(container)
        points_container = QVBoxLayout(points)
        points_container.addWidget(QLabel('Entries:'))
        self.input_exe_dataset_points = QLineEdit()
        points_container.addWidget(self.input_exe_dataset_points)
        container_layout.addWidget(points, stretch=5)

        button = QPushButton('Create')
        button.clicked.connect(self.exe_dataset)
        container_layout.addWidget(button, stretch=3)

        self.input_param_exe_dataset = QFrame(container)
        self.input_layout_exe_dataset = QVBoxLayout(self.input_param_exe_dataset)
        self.flo_lay_exe_dataset_generator.addWidget(self.input_param_exe_dataset)

        self.alert_exe_dataset = QLabel('')
        self.flo_lay_exe_dataset_generator.addWidget(self.alert_exe_dataset)

        self.con_win_exe_dataset_generator.setWindowTitle('Create Dataset')
        self.con_win_exe_dataset_generator.setFixedSize(800, 450)
        self.con_win_exe_dataset_generator.show()
    def exe_dataset(self):
        try:
            dataset_generator_name = self.input_exe_dataset_rel_dataset_generator.text()
            dataset_generator_id = self.db.RetrieveDatasetGeneratorID(dataset_generator_name)
            if dataset_generator_id == None:
                raise Exception('dataset generator does not exist')
            dataset_program_name = self.input_exe_dataset_rel_program.text()
            dataset_program_id = self.db.RetrieveProgramID(dataset_program_name)
            if dataset_program_id == None:
                raise Exception('program does not exist')
            dataset_program_params = self.db.RetrieveProgram(dataset_program_id)[2]
            dataset_machine_name = self.input_exe_dataset_rel_machine.text()
            dataset_machine_id = self.db.RetrieveMachineID(dataset_machine_name)
            if dataset_machine_id == None:
                raise Exception('machine does not exist')
            dataset_name = self.input_exe_dataset_name.text()
            if self.db.RetrieveDatasetID(dataset_name) != None:
                raise Exception('dataset already exists')
            CheckString(dataset_name, 'DATASET')
            points = self.input_exe_dataset_points.text()
            if not points.isdecimal():
                raise Exception('points must be integer')
            points = int(points)
            if points <= 0:
                raise Exception('points must be greater than 0')

            self.alert_exe_dataset.setText('')
            loaded_program = LoadFunctions(f'database/{self.db.name}db/programs/{dataset_program_name}.py')
            loaded_program = loaded_program[dataset_program_name]

            sampler = LoadSampler(f'database/{self.db.name}db/dataset_generators/{dataset_generator_name}.py', dataset_generator_name)

            inputs = None
            if self.generator_inputs == True:
                inputs = []
                hints = get_type_hints(sampler.__init__)
                i = 0
                for hint in hints:
                    input = self.layout_generator_input_edit.itemAt(i).widget().text()

                    inputs.append(hints[hint](input))
                    i = i + 1

            dataset_generator = DatasetManager(sampler, dataset_machine_name, loaded_program, dataset_program_params, self.db.name)
            if inputs != None:
                dataset_generator.GenerateDataset(dataset_name, points, inputs)
            else:
                dataset_generator.GenerateDataset(dataset_name, points)
        except Exception as e:
            message = str(e)
            if message == 'dataset generator does not exist':
                message = 'Dataset generator does not exist'
            if message == 'program does not exist':
                message = 'Program does not exist'
            if message == 'machine does not exist':
                message = 'Machine does not exist'
            if message == 'dataset already exists':
                message = 'Dataset already exists'
            if message[0] == 'D':
                message = 'Name must be an alphanumeric string with up to 32 characters'
            if message == 'points must be integer':
                message = 'Points must be an integer'
            if message == 'points must be greater than 0':
                message = 'Points must be greater than 0'
            self.alert_exe_dataset.setText(message)
    def exe_dataset_edited(self):
        self._clear_exe_dataset_parameters()
        generator_name = self.input_exe_dataset_rel_dataset_generator.text()
        generator_id = self.db.RetrieveDatasetGeneratorID(generator_name)
        self.generator_inputs = False
        if generator_id == None:
            return
        sampler = LoadSampler(f'database/{self.db.name}db/dataset_generators/{generator_name}.py', generator_name)
        inputs = get_type_hints(sampler.__init__)
        if len(inputs.keys()) == 0:
            return
        self.generator_inputs = True
        self.generator_input_name_container = QWidget(self.input_param_exe_dataset)
        layout_generator_input_name = QHBoxLayout(self.generator_input_name_container)
        self.input_layout_exe_dataset.addWidget(self.generator_input_name_container)
        self.generator_input_edit_container = QWidget(self.input_param_exe_dataset)
        self.layout_generator_input_edit = QHBoxLayout(self.generator_input_edit_container)
        self.input_layout_exe_dataset.addWidget(self.generator_input_edit_container)
        for input in inputs:
            layout_generator_input_name.addWidget(QLabel(f'{input}: {inputs[input]}'))
            self.layout_generator_input_edit.addWidget(QLineEdit())
    def _clear_exe_dataset_parameters(self):
        while self.input_layout_exe_dataset.count():
                item = self.input_layout_exe_dataset.takeAt(0)
                widget = item.widget()
                if widget is not None:
                    widget.deleteLater()
    def execute_approximation_technique(self):
        self.con_win_exe_app_tec = QWidget()
        self.flo_lay_exe_app_tec = QVBoxLayout(self.con_win_exe_app_tec)
        container = QGroupBox()
        self.flo_lay_exe_app_tec.addWidget(container)
        container_layout = QHBoxLayout(container)

        relations = QWidget(self.con_win_exe_app_tec)
        relations_container = QVBoxLayout(relations)
        relations_container.addWidget(QLabel('Program:'))
        self.input_exe_approximation_program = QLineEdit()
        relations_container.addWidget(self.input_exe_approximation_program)
        relations_container.addWidget(QLabel('Approximation Technique:'))
        self.input_exe_approximation_technique = QLineEdit()
        self.input_exe_approximation_technique.textEdited.connect(self.exe_approximation_edited)
        relations_container.addWidget(self.input_exe_approximation_technique)
        relations_container.addWidget(QLabel('Training Dataset:'))
        self.input_exe_approximation_training_dataset = QLineEdit()
        relations_container.addWidget(self.input_exe_approximation_training_dataset)
        relations_container.addWidget(QLabel('Testing Dataset:'))
        self.input_exe_approximation_testing_dataset = QLineEdit()
        relations_container.addWidget(self.input_exe_approximation_testing_dataset)
        container_layout.addWidget(relations, stretch=5)

        name = QWidget(self.con_win_exe_app_tec)
        name_container = QVBoxLayout(name)
        name_container.addWidget(QLabel('Name:'))
        self.input_exe_approximation_name = QLineEdit()
        name_container.addWidget(self.input_exe_approximation_name)
        container_layout.addWidget(name, stretch=5)

        button = QPushButton('Confirm')
        button.clicked.connect(self.exe_approximation_technique)
        container_layout.addWidget(button, stretch=3)
        self.flo_lay_exe_app_tec.addWidget(container)


        self.input_param_exe_approximation = QFrame(container)
        self.input_layout_exe_approximation = QVBoxLayout(self.input_param_exe_approximation)
        self.flo_lay_exe_app_tec.addWidget(self.input_param_exe_approximation)

        self.alert_exe_approximation = QLabel('')
        self.flo_lay_exe_app_tec.addWidget(self.alert_exe_approximation)
        
        self.con_win_exe_app_tec.setWindowTitle('Approximate dataset')
        self.con_win_exe_app_tec.setFixedSize(800, 450)
        self.con_win_exe_app_tec.show()
    def exe_approximation_technique(self):        
        try:
            approximation_program = self.input_exe_approximation_program.text()
            approximation_program_id = self.db.RetrieveProgramID(approximation_program)
            if approximation_program_id == None:
                raise Exception('program does not exist')
            approximation_program_params = self.db.RetrieveProgram(approximation_program_id)[2]
            approximation_technique = self.input_exe_approximation_technique.text()
            approximation_technique_id = self.db.RetrieveApproxTechID(approximation_technique)
            if approximation_technique_id == None:
                raise Exception('approximation technique does not exist')
            approximation_training_dataset = self.input_exe_approximation_training_dataset.text()
            approximation_training_dataset_id = self.db.RetrieveDatasetID(approximation_training_dataset)
            if approximation_training_dataset_id == None:
                raise Exception('training dataset does not exist')
            approximation_testing_dataset = self.input_exe_approximation_testing_dataset.text()
            approximation_testing_dataset_id = self.db.RetrieveDatasetID(approximation_testing_dataset)
            if approximation_testing_dataset_id == None:
                raise Exception('testing dataset does not exist')

            approximation_name = self.input_exe_approximation_name.text()
            if self.db.RetrieveApproxHistID(approximation_name) != None:
                raise Exception('approximation already exists')
            CheckString(approximation_name, 'APPROXIMATION')
            self.alert_exe_approximation.setText('')

            loaded_program = LoadFunctions(f'database/{self.db.name}db/programs/{approximation_program}.py')
            loaded_program = loaded_program[approximation_program]
            loaded_approximator = LoadApproximator(f'database/{self.db.name}db/approximation_techniques/{approximation_technique}.py', approximation_technique)

            inputs = None
            if self.approximation_inputs == True:
                inputs = []
                hints = get_type_hints(loaded_approximator.__init__)
                i = 0
                for hint in hints:
                    input = self.layout_approximation_input_edit.itemAt(i).widget().text()

                    inputs.append(hints[hint](input))
                    i = i + 1

            if inputs != None:
                approximator = loaded_approximator(*inputs)
            else:
                approximator = loaded_approximator()

            approximator.SetName(approximation_technique)
            recorder = ApproximatorRecorder(loaded_program, approximation_program_params, measure_approximation_history=True, measure_flops=True, measure_time=True, measure_memory=True, measure_energy=True, measure_temperature=True, database=self.db.name)
            recorder.SetApproximationAlgorithm(approximator)
            recorder.Train(approximation_training_dataset_id)
            recorder.Test(approximation_name, approximation_testing_dataset_id)

        except Exception as e:
            message = str(e)
            if message == 'program does not exist':
                message ='Program does not exist'
            if message == 'approximation technique does not exist':
                message ='Approximation technique does not exist'
            if message == 'training dataset does not exist':
                message ='Training dataset does not exist'
            if message == 'testing dataset does not exist':
                message ='Testing dataset does not exist'
            if message == 'approximation already exists':
                message ='Approximation already exists'
            if message[0] == 'A':
                message = 'Name must be an alphanumeric string with up to 32 characters'
            self.alert_exe_approximation.setText(message)
    def exe_approximation_edited(self):
        self._clear_exe_approximation_parameters()

        approximation_name = self.input_exe_approximation_technique.text()
        approximation_id = self.db.RetrieveApproxTechID(approximation_name)
        self.approximation_inputs = False
        if approximation_id == None:
            return
        approximator = LoadApproximator(f'database/{self.db.name}db/approximation_techniques/{approximation_name}.py', approximation_name)
        inputs = get_type_hints(approximator.__init__)
        if len(inputs.keys()) == 0:
            return
        self.approximation_inputs = True
        self.approximation_input_name_container = QWidget(self.input_param_exe_approximation)
        layout_approximation_input_name = QHBoxLayout(self.approximation_input_name_container)
        self.input_layout_exe_approximation.addWidget(self.approximation_input_name_container)
        self.approximation_input_edit_container = QWidget(self.input_param_exe_approximation)
        self.layout_approximation_input_edit = QHBoxLayout(self.approximation_input_edit_container)
        self.input_layout_exe_approximation.addWidget(self.approximation_input_edit_container)
        for input in inputs:
            layout_approximation_input_name.addWidget(QLabel(f'{input}: {inputs[input]}'))
            self.layout_approximation_input_edit.addWidget(QLineEdit())
    def _clear_exe_approximation_parameters(self):
        while self.input_layout_exe_approximation.count():
                item = self.input_layout_exe_approximation.takeAt(0)
                widget = item.widget()
                if widget is not None:
                    widget.deleteLater()
    def execute_autotuning_technique(self):
        self.con_win_exe_aut_tec = QWidget()
        self.flo_lay_exe_aut_tec = QVBoxLayout(self.con_win_exe_aut_tec)
        container = QGroupBox()
        self.flo_lay_exe_aut_tec.addWidget(container)
        container_layout = QHBoxLayout(container)
    
        relations = QWidget(self.con_win_exe_aut_tec)
        relations_container = QVBoxLayout(relations)
        relations_container.addWidget(QLabel('Program:'))
        self.input_exe_autotuning_program = QLineEdit()
        relations_container.addWidget(self.input_exe_autotuning_program)
        relations_container.addWidget(QLabel('Machine:'))
        self.input_exe_autotuning_machine = QLineEdit()
        relations_container.addWidget(self.input_exe_autotuning_machine)
        relations_container.addWidget(QLabel('Autotuning Technique:'))
        self.input_exe_autotuning_technique = QLineEdit()
        self.input_exe_autotuning_technique.textEdited.connect(self.exe_autotuning_edited)
        relations_container.addWidget(self.input_exe_autotuning_technique)
        relations_container.addWidget(QLabel('*Approximation Technique:'))
        self.input_exe_autotuning_approximation = QLineEdit()
        relations_container.addWidget(self.input_exe_autotuning_approximation)
        relations_container.addWidget(QLabel('*Training Dataset:'))
        self.input_exe_autotuning_dataset = QLineEdit()
        relations_container.addWidget(self.input_exe_autotuning_dataset)
        container_layout.addWidget(relations, stretch=5)

        names = QWidget(self.con_win_exe_aut_tec)
        names_layout = QVBoxLayout(names)
        names_layout.addWidget(QLabel('Names:'))
        self.input_exe_autotuning_names = QLineEdit()
        names_layout.addWidget(self.input_exe_autotuning_names)
        container_layout.addWidget(names, stretch=5)

        iterations = QWidget(self.con_win_exe_aut_tec)
        iterations_layout = QVBoxLayout(iterations)
        iterations_layout.addWidget(QLabel('Iterations:'))
        self.input_exe_autotuning_iterations = QLineEdit()
        iterations_layout.addWidget(self.input_exe_autotuning_iterations)
        container_layout.addWidget(iterations)

        button = QPushButton('Confirm')
        button.clicked.connect(self.exe_autotuning_technique)
        container_layout.addWidget(button, stretch=3)
        self.flo_lay_exe_aut_tec.addWidget(container, stretch=4)
        self.flo_lay_exe_aut_tec.addWidget(QLabel('*Approximation Technique and Training Dataset are not mandatory'), stretch=1)

        self.input_param_exe_autotuning = QFrame(container)
        self.input_layout_exe_autotuning = QVBoxLayout(self.input_param_exe_autotuning)
        self.flo_lay_exe_aut_tec.addWidget(self.input_param_exe_autotuning)

        self.alert_exe_autotuning = QLabel('')
        self.flo_lay_exe_aut_tec.addWidget(self.alert_exe_autotuning, stretch=1)

        self.con_win_exe_aut_tec.setWindowTitle('Optimize program')
        self.con_win_exe_aut_tec.setFixedSize(800, 450)
        self.con_win_exe_aut_tec.show()
    def exe_autotuning_technique(self):
        try:
            autotuning_program = self.input_exe_autotuning_program.text()
            autotuning_program_id = self.db.RetrieveProgramID(autotuning_program)
            if autotuning_program_id == None:
                raise Exception('program does not exist')
            autotuning_program_params = self.db.RetrieveProgram(autotuning_program_id)[2]
            autotuning_machine = self.input_exe_autotuning_machine.text()
            autotuning_machine_id = self.db.RetrieveMachineID(autotuning_machine)
            if autotuning_machine_id == None:
                raise Exception('machine does not exist')
            autotuning_technique = self.input_exe_autotuning_technique.text()
            autotuning_technique_id = self.db.RetrieveAutotuningTechID(autotuning_technique)
            if autotuning_technique_id == None:
                raise Exception('autotuning technique does not exist')
            autotuning_approximation = self.input_exe_autotuning_approximation.text()
            autotuning_dataset = self.input_exe_autotuning_dataset.text()
            if autotuning_approximation == "" and autotuning_dataset != "":
                raise Exception('if dataset is defined, aproximation must also be defined')
            if autotuning_approximation != "" and autotuning_dataset == "":
                raise Exception('if aproximation is defined, dataset must also be defined')
            if autotuning_approximation != "":
                autotuning_approximation_id = self.db.RetrieveApproxTechID(autotuning_approximation)
                if autotuning_approximation_id == None:
                    raise Exception('approximation technique does not exist')
            if autotuning_dataset != "":
                autotuning_dataset_id = self.db.RetrieveDatasetID(autotuning_dataset)
                if autotuning_dataset_id == None:
                   raise Exception('dataset does not exist')
            autotuning_names = self.input_exe_autotuning_names.text()
            autotuning_names = autotuning_names.split(', ')
            for name in autotuning_names:
                CheckString(name, 'OPTIMIZATIONS')
                name_id = self.db.RetrieveAutotuningHistID(name)
                if name_id != None:
                    raise Exception('optimization already exists')

            iterations = self.input_exe_autotuning_iterations.text()
            if not iterations.isdecimal():
                raise Exception('iterations must be integer')
            iterations = int(iterations)
            if iterations <= 0:
                raise Exception('iterations must be greater than 0')

            loaded_program = LoadFunctions(f'database/{self.db.name}db/programs/{autotuning_program}.py')
            loaded_program = loaded_program[autotuning_program]

            loaded_autotuning = LoadOptimizer(f'database/{self.db.name}db/autotuning_techniques/{autotuning_technique}.py', autotuning_technique)

            inputs = None
            if self.autotuning_inputs == True:
                inputs = []
                hints = get_type_hints(loaded_autotuning.__init__)
                i = 0
                for hint in hints:
                    input = self.layout_autotuning_input_edit.itemAt(i).widget().text()

                    inputs.append(hints[hint](input))
                    i = i + 1
            if inputs != None:
                optimizer = loaded_autotuning(*inputs)
            else:
                optimizer = loaded_autotuning()            
            optimizer.SetName(autotuning_technique)

            recorder = OptimizationRecorder(autotuning_machine, loaded_program, autotuning_program_params, measure_optimizing_history=True, measure_time=True, measure_memory=True, measure_energy=True, measure_temperature=True, database=self.db.name)
            recorder.SetAutotuningAlgorithm(optimizer)
            recorder.Optimize(autotuning_names, iterations, 'executions', len(autotuning_names))
        except Exception as e:
            message = str(e)
            if message == 'program does not exist':
                message = 'Program does not exist'
            if message == 'machine does not exist':
                message = 'Machine does not exist'
            if message == 'autotuning technique does not exist':
                message = 'Autotuning technique does not exist'
            if message == 'if dataset is defined, aproximation must also be defined':
                message = 'Approximaion technique is undefined'
            if message == 'if aproximation is defined, dataset must also be defined':
                message = 'Dataet is undefined'
            if message == 'approximation technique does not exist':
                message = 'Approximation technique does not exist'
            if message == 'dataset does not exist':
                message = 'Dataset does not exist'
            if message[0] == 'O':
                message = 'Name must be an alphanumeric string with up to 32 characters'
            if message == 'optimization already exists':
                message = 'Optimization already exists'
            if message == 'iterations must be integer':
                message = 'Iterations must be an integer'
            if message == 'iterations must be greater than 0':
                message = 'Iterations must be greater than 0'
            self.alert_exe_autotuning.setText(message)
            return       
    def exe_autotuning_edited(self):
        self._clear_exe_autotuning_parameters()
        autotuning_name = self.input_exe_autotuning_technique.text()
        autotuning_id = self.db.RetrieveAutotuningTechID(autotuning_name)
        self.autotuning_inputs = False
        if autotuning_id == None:
            return
        loaded_autotuning = LoadOptimizer(f'database/{self.db.name}db/autotuning_techniques/{autotuning_name}.py', autotuning_name)
        inputs = get_type_hints(loaded_autotuning.__init__)
        if len(inputs.keys()) == 0:
            return
        self.autotuning_inputs = True
        self.autotuning_input_name_container = QWidget(self.input_param_exe_autotuning)
        layout_autotuning_input_name = QHBoxLayout(self.autotuning_input_name_container)
        self.input_layout_exe_autotuning.addWidget(self.autotuning_input_name_container)
        self.autotuning_input_edit_container = QWidget(self.input_param_exe_autotuning)
        self.layout_autotuning_input_edit = QHBoxLayout(self.autotuning_input_edit_container)
        self.input_layout_exe_autotuning.addWidget(self.autotuning_input_edit_container)
        for input in inputs:
            layout_autotuning_input_name.addWidget(QLabel(f'{input}: {inputs[input]}'))
            self.layout_autotuning_input_edit.addWidget(QLineEdit())
    def _clear_exe_autotuning_parameters(self):
        while self.input_layout_exe_autotuning.count():
                item = self.input_layout_exe_autotuning.takeAt(0)
                widget = item.widget()
                if widget is not None:
                    widget.deleteLater()
    def remove(self):
        self.con_win_rem = QWidget()
        self.float_lay_rem = QVBoxLayout(self.con_win_rem)
        container = QWidget(self.con_win_rem)
        self.container_layout = QHBoxLayout(container)
        table = QWidget(container)
        table_layout = QVBoxLayout(table)
        table_layout.addWidget(QLabel('Table:'))
        self.selected_table = 0
        comb = QComboBox(table)
        comb.addItem('Machines')
        comb.addItem('Programs')
        comb.addItem('Dataset generators')
        comb.addItem('Datasets')
        comb.addItem('Approximation techniques')
        comb.addItem('Approximations')
        comb.addItem('Autotuning techniques')
        comb.addItem('Optimizations')
        comb.currentIndexChanged.connect(lambda: setattr(self, 'selected_table', comb.currentIndex()))    
        table_layout.addWidget(comb)
        self.container_layout.addWidget(table, stretch=5)
        name = QWidget(container)
        name_layout = QVBoxLayout(name)
        name_layout.addWidget(QLabel('Name:'))
        self.rem_name = QLineEdit()
        name_layout.addWidget(self.rem_name)
        self.container_layout.addWidget(name, stretch=5)
        button = QPushButton('Confirm')
        button.clicked.connect(self.remove_data)
        self.container_layout.addWidget(button, stretch=3)
        self.float_lay_rem.addWidget(container)
        self.rem_alert = QLabel('')
        self.float_lay_rem.addWidget(self.rem_alert)
        self.con_win_rem.setWindowTitle('Remove data')
        self.con_win_rem.setFixedSize(800, 225)
        self.con_win_rem.show()
    def remove_data(self):
        try:
            table = list(tables.keys())[self.selected_table]
            name = self.rem_name.text()
            id = self.db.RetrieveGenericID(table, name)
            if id == None:
                raise Exception('entry does not exist')
            self.rem_alert.setText('')

            self.db.RemoveGeneric(table, id)
        except Exception as e:
            print(e)
            if str(e) == 'entry does not exist':
                self.rem_alert.setText(f"""Entry {name} does not exist in {list(tables.keys())[self.selected_table]}""")
                return
    def select_entry(self, cell):
        id = self.table_list.item(cell.row(), 0).text()
        data = self.db.RetrieveGeneric(self.viewing, id)
        self.viewing_relations = data
        self.viewing_table = self.viewing
        self.show_relations(data)
        self.show_data(id)
    def show_relations(self, data):
        parents_tree = [[data, self.viewing_table, -1, 0]]
        queue = [[data, self.viewing_table, -1, 0]]
        while len(queue) > 0:
            current = queue[0]
            parents = tables_parents[current[1]]
            current_index = parents_tree.index(current) if current in parents_tree else -1
            if parents != None:
                for parent in parents:
                    if type(parents[parent]) == int:
                        id = self.db.RetrieveGeneric(parent, current[0][parents[parent]])
                        if id != None:
                            queue.append([id, parent, current_index, current[3]-1])
                            parents_tree.append([id, parent, current_index, current[3]-1])
                    else:
                        for a in parents[parent]:
                            id = self.db.RetrieveGeneric(parent, current[0][a])
                            if id != None:
                                queue.append([id, parent, current_index, current[3]-1])
                                parents_tree.append([id, parent, current_index, current[3]-1])
            queue.pop(0)
        children_tree = [[data, self.viewing_table, -1, 0]]
        queue = [[data, self.viewing_table, -1, 0]]
        while len(queue) > 0:
            current = queue[0]
            children = tables_children[current[1]]
            current_index = children_tree.index(current) if current in children_tree else -1
            if children != None:
                for child in children:
                    if type(children[child]) == str:
                        id = self.db.RetrieveGenericFromRelation(child, children[child],current[0][0])
                        if id != None:
                            if type(id) == list:
                                for a in id:
                                    queue.append([a, child, current_index, current[3]+1])
                                    children_tree.append([a, child, current_index, current[3]+1])
                            else:
                                queue.append([id, child, current_index, current[3]+1])
                                children_tree.append([id, child, current_index, current[3]+1])
                    else:
                        for column in children[child]:
                            id = self.db.RetrieveGenericFromRelation(child, column, current[0][0])
                            if id != None:
                                if type(id) == list:
                                    for a in id:
                                        queue.append([a, child, current_index, current[3]+1])
                                        children_tree.append([a, child, current_index, current[3]+1])
                                else:
                                    queue.append([id, child, current_index, current[3]+1])
                                    children_tree.append([id, child, current_index, current[3]+1])
            queue.pop(0)
        depths = {}
        for entry in parents_tree:
            depths[entry[3]] = 0
        for entry in parents_tree:
            entry.append(depths[entry[3]])
            depths[entry[3]] = depths[entry[3]] + 1
        for entry in children_tree:
            depths[entry[3]] = 0
        for entry in children_tree:
            entry.append(depths[entry[3]])
            depths[entry[3]] = depths[entry[3]] + 1
        self.relational_diagram.clear()
        for entry in parents_tree:
            if entry[2]== -1:
                continue
            self.relational_diagram.addItem(QGraphicsLineItem(100+entry[3]*200, 100+entry[4]*150, 100+parents_tree[entry[2]][3]*200, 100+parents_tree[entry[2]][4]*150))
        for entry in children_tree:
            if entry[2]== -1:
                continue
            self.relational_diagram.addItem(QGraphicsLineItem(100+entry[3]*200, 100+entry[4]*150, 100+children_tree[entry[2]][3]*200, 100+children_tree[entry[2]][4]*150))
        for entry in parents_tree:
            node = QGraphicsItemGroup()
            table_name = QGraphicsSimpleTextItem(entry[1])
            table_name.setPos(65+entry[3]*200, 50+entry[4]*150)
            node.addToGroup(table_name)
            entry_rect = QGraphicsRectItem(65+entry[3]*200, 70+entry[4]*150, 75, 50)
            entry_rect.setBrush(tables_colors[entry[1]])
            node.addToGroup(entry_rect)
            entry_name = QGraphicsSimpleTextItem(entry[0][1])
            entry_name.setPos(70+entry[3]*200, 95+entry[4]*150)
            node.addToGroup(entry_name)
            self.relational_diagram.addItem(node)
        for entry in children_tree:
            node = QGraphicsItemGroup()
            table_name = QGraphicsSimpleTextItem(entry[1])
            table_name.setPos(65+entry[3]*200, 50+entry[4]*150)
            node.addToGroup(table_name)
            entry_rect = QGraphicsRectItem(65+entry[3]*200, 70+entry[4]*150, 75, 50)
            entry_rect.setBrush(tables_colors[entry[1]])
            node.addToGroup(entry_rect)
            entry_name = QGraphicsSimpleTextItem(entry[0][1])
            entry_name.setPos(70+entry[3]*200, 95+entry[4]*150)
            node.addToGroup(entry_name)
            self.relational_diagram.addItem(node)
    def show_data(self, id):
        previous_data = self.lower_layout.takeAt(0)
        if previous_data is not None:
            previous_data = previous_data.widget()
            if previous_data is not None:
                previous_data.deleteLater()

        self.entry_data = QWidget(self.lower_container)
        self.lower_layout.addWidget(self.entry_data)

        self.viewing_functions[self.viewing_table](id)
    def view_machine(self, id):
        data = self.db.RetrieveMachineData(id)
        layout = QHBoxLayout(self.entry_data)
        
        left_container = QFrame(self.entry_data)
        left_container.setFrameStyle(QFrame.Box | QFrame.Plain)
        left_container.setLineWidth(1)
        left_layout = QVBoxLayout(left_container)
        layout.addWidget(left_container)
        
        table = QLabel('ENTRY')
        table.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        left_layout.addWidget(table)
                    
        id = QLabel(f'ID : {id}')
        left_layout.addWidget(id)
        
        name = QLabel(f'Name: {data['NAME']}')
        left_layout.addWidget(name)
        
        left_layout.addWidget(QLabel(''))
        
        ope_sys =QLabel(f'Operational System')
        ope_sys.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        left_layout.addWidget(ope_sys)
        
        os = QLabel(f'OS: {data['OS']}')
        left_layout.addWidget(os)
        
        release = QLabel(f'Release :{data['RELEASE']}')
        left_layout.addWidget(release)
        
        version = QLabel(f'Version: {data['VERSION']}')
        left_layout.addWidget(version)
        
        middle_container = QFrame(self.entry_data)
        middle_container.setFrameStyle(QFrame.Box | QFrame.Plain)
        middle_container.setLineWidth(1)
        middle_layout = QVBoxLayout(middle_container)
        layout.addWidget(middle_container)
        
        hardware = QLabel('Hardware')
        middle_layout.addWidget(hardware)
        hardware.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        
        aux_container = QWidget(middle_container)
        aux_layout = QHBoxLayout(aux_container)
        middle_layout.addWidget(aux_container)
        aux_layout.addWidget(QLabel('Processor Architecture:'))
        aux_container_internal = QWidget(aux_container)
        aux_container_internal_layout = QVBoxLayout(aux_container_internal)
        aux_layout.addWidget(aux_container_internal)
        architecture1 = QLabel(data['PROCESSOR_ARCHITECTURE1'])
        architecture2 = QLabel(data['PROCESSOR_ARCHITECTURE2'])
        aux_container_internal_layout.addWidget(architecture1)
        aux_container_internal_layout.addWidget(architecture2)

        instruction_set = QLabel(f'Instruction Set: {data['INSTRUCTION_SET']}')
        middle_layout.addWidget(instruction_set)
        
        cores = QLabel(f'CPU Cores: {data['CPU_CORES']}')
        middle_layout.addWidget(cores)
        
        memory = QLabel(f'Memory: {data['MEMORY']}B')
        middle_layout.addWidget(memory)
        
        right_container = QFrame(self.entry_data)
        right_container.setFrameStyle(QFrame.Box | QFrame.Plain)
        right_container.setLineWidth(1)
        right_layout = QVBoxLayout(right_container)
        layout.addWidget(right_container)
        
        NIC = QLabel('Network Interface Card(s)')
        NIC.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        right_layout.addWidget(NIC)
        
        for i in range(5):
            nic = data[f'NIC{i}']
            if nic != 0:
                nic_widget = QLabel(f'{i}: {nic}')
                right_layout.addWidget(nic_widget)
        
        layout.addItem(QSpacerItem(0, 0, hData=QSizePolicy.Expanding, vData=QSizePolicy.Minimum))
    def view_text_edit(self, id):
        data = self.db.RetrieveGeneric(self.viewing_table, id)
        layout = QHBoxLayout(self.entry_data)

        folder = self.viewing_table.lower()
        if folder[-1] != 's':
            folder = folder + 's'
        path = f'database/{self.db.name}db/{folder}/{data[1]}.py'

        left_container = QFrame(self.entry_data)
        left_container.setFrameStyle(QFrame.Box | QFrame.Plain)
        left_container.setLineWidth(1)
        left_layout = QVBoxLayout(left_container)
        layout.addWidget(left_container, stretch=1)

        table = QLabel('ENTRY')
        table.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        left_layout.addWidget(table)

        id = QLabel(f'ID : {id}')
        left_layout.addWidget(id)

        name = QLabel(f'Name: {data[1]}')
        left_layout.addWidget(name)

        button = QPushButton('Save Changes')
        left_layout.addWidget(button)

        with open(path, 'r') as file:
            text = file.read()
        self.text_editor = QPlainTextEdit(text)
        layout.addWidget(self.text_editor, stretch=7)

        button.clicked.connect(lambda: self.save_changes(path))
    def save_changes(self, path):
        text = self.text_editor.toPlainText()
        with open(path, 'w') as file:
            file.truncate(0)
            file.write(text)
        self.text_editor.setPlainText(text)
    def view_dataset(self, id):
        data = self.db.RetrieveDatasetData(id)
        dataset = self.db.RetrieveDataset(id)

        layout = QHBoxLayout(self.entry_data)
        left_container = QFrame(self.entry_data)
        left_container.setFrameStyle(QFrame.Box | QFrame.Plain)
        left_container.setLineWidth(1)
        left_layout = QVBoxLayout(left_container)
        layout.addWidget(left_container)

        table = QLabel('ENTRY')
        table.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        left_layout.addWidget(table)

        id = QLabel(f'ID : {id}')
        left_layout.addWidget(id)
                
        name = QLabel(f'Name: {data[1]}')
        left_layout.addWidget(name)

        left_layout.addWidget(QLabel(''))

        dimensions = QLabel('DIMENSIONS')
        dimensions.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        left_layout.addWidget(dimensions)

        inputs = QLabel(f'Inputs: {dataset.shape[1]-1}')
        left_layout.addWidget(inputs)

        entries = QLabel(f'Entries: {dataset.shape[0]}')
        left_layout.addWidget(entries)

        middle_container = QFrame(self.entry_data)
        middle_container.setFrameStyle(QFrame.Box | QFrame.Plain)
        middle_container.setLineWidth(1)
        middle_layout = QVBoxLayout(middle_container)
        layout.addWidget(middle_container)

        dataset_table = QTableWidget(middle_container)
        dataset_table.setRowCount(0)
        dataset_table.setColumnCount(0)
        dataset_table.setRowCount(dataset.shape[0])
        dataset_table.setColumnCount(dataset.shape[1])
        dataset_table.setHorizontalHeaderLabels(dataset.columns.values)
        for i in range(len(dataset.columns.values)):
            dataset_table.horizontalHeaderItem(i).setBackground(QColor('#C0C0C0'))

        i = 0
        for column in dataset.columns.values:
            for j in range(dataset.shape[0]):
                    dataset_table.setItem(j, i, QTableWidgetItem(str(dataset[column][j])))
            i = (i + 1) % len(dataset.columns.values)

        middle_layout.addWidget(dataset_table)
    def view_approximation(self, id):
        analyser = ApproximationAnalyser(self.db.name)

        data = self.db.RetrieveApproxHistData(id)

        layout = QHBoxLayout(self.entry_data)
        container1 = QFrame(self.entry_data)
        container1.setFrameStyle(QFrame.Box | QFrame.Plain)
        container1.setLineWidth(1)
        layout1 = QVBoxLayout(container1)
        layout.addWidget(container1)

        table = QLabel('APPROXIMATION')
        table.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        layout1.addWidget(table)

        ID = QLabel(f'ID : {id}')
        layout1.addWidget(ID)

        name = QLabel(f'Name: {data[1]}')
        layout1.addWidget(name)

        container2 = QFrame(self.entry_data)
        container2.setFrameStyle(QFrame.Box | QFrame.Plain)
        container2.setLineWidth(1)
        layout2 = QVBoxLayout(container2)
        layout.addWidget(container2)

        basic_metrics = QLabel('BASIC METRICS')
        basic_metrics.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        layout2.addWidget(basic_metrics)

        RMSE = QLabel(f'RMSE: {analyser.RMSE(id):.3e}')
        layout2.addWidget(RMSE)

        GAE = QLabel(f'GAE: {analyser.GAE(id):.3e}')
        layout2.addWidget(GAE)

        Covariance = QLabel(f'Covariance {analyser.Covariance(id):.3e}')
        layout2.addWidget(Covariance)

        Pearson = QLabel(f'Person Correlation {analyser.PearsonCorrelation(id):.3e}')
        layout2.addWidget(Pearson)

        container3 = QFrame(self.entry_data)
        container3.setFrameStyle(QFrame.Box | QFrame.Plain)
        container3.setLineWidth(1)
        layout3 = QVBoxLayout(container3)
        layout.addWidget(container3)

        tra_resources = QLabel('TRAINING RESOURCES')
        tra_resources.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        layout3.addWidget(tra_resources)

        training_resources = analyser.GetTrainingResources(id)

        training_time = QLabel(f'Training Time: {training_resources["time"]:.3e}')
        layout3.addWidget(training_time)

        training_energy = QLabel(f'Training Energy: {training_resources["energy"]:.3e}')
        layout3.addWidget(training_energy)

        training_temperature = QLabel(f'Training Temperature: {training_resources["temperature"]:.3e}')
        layout3.addWidget(training_temperature)

        training_memory = QLabel(f'Training Memory: {training_resources["memory"]:.3e}')
        layout3.addWidget(training_memory)

        approximation_resources = QLabel('APPROXIMATION RESOURCES')
        approximation_resources.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        layout3.addWidget(approximation_resources)

        approximation_resources = analyser.GetApproximationResources(id)

        approximation_time = QLabel(f'Approximation Time: Avg-{approximation_resources["time"]["avg"]:.3e} STD-{approximation_resources["time"]["std"]:.3e}')
        layout3.addWidget(approximation_time)

        approximation_energy = QLabel(f'Approximation Energy: Avg-{approximation_resources["energy"]["avg"]:.3e} STD-{approximation_resources["energy"]["std"]:.3e}')
        layout3.addWidget(approximation_energy)

        approximation_temperature = QLabel(f'Approximation Temperature: {approximation_resources["temperature"]["avg"]:.3e} STD-{approximation_resources["temperature"]["std"]:.3e}')
        layout3.addWidget(approximation_temperature)

        container4 = QFrame(self.entry_data)
        container4.setFrameStyle(QFrame.Box | QFrame.Plain)
        container4.setLineWidth(1)
        layout4 = QVBoxLayout(container4)
        layout.addWidget(container4)

        approx_stability = QLabel('APPROXIMATION STABILITY')
        approx_stability.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        layout4.addWidget(approx_stability)

        similar_ids = analyser.ListApproximations(self.db.RetrieveProgram(data[2])[1], self.db.RetrieveApproxTech(data[5]), data[3], data[4])

        approx_stability_data = analyser.GetApproximationStability(similar_ids)

        approx_sta_RMSE = QLabel(f'RMSE: Avg-{approx_stability_data["RMSE"]["avg"]:.3e} STD-{approx_stability_data["RMSE"]["std"]:.3e}')
        layout4.addWidget(approx_sta_RMSE)

        approx_sta_GAE = QLabel(f'GAE: Avg-{approx_stability_data["GAE"]["avg"]:.3e} STD-{approx_stability_data["GAE"]["std"]:.3e}')
        layout4.addWidget(approx_sta_GAE)

        approx_sta_covariance = QLabel(f'Covariance: Avg-{approx_stability_data["covariance"]["avg"]:.3e} STD-{approx_stability_data["covariance"]["std"]:.3e}')
        layout4.addWidget(approx_sta_covariance)

        approx_sta_Pearson = QLabel(f'Pearson Correlation: Avg-{approx_stability_data["Pearson"]["avg"]:.3e} STD-{approx_stability_data["Pearson"]["std"]:.3e}')
        layout4.addWidget(approx_sta_Pearson)

        container5 = QFrame(self.entry_data)
        container5.setFrameStyle(QFrame.Box | QFrame.Plain)
        container5.setLineWidth(1)
        layout5 = QVBoxLayout(container5)
        layout.addWidget(container5)

        training_resource_stability = QLabel('TRAINING RESOURCE STABILITY')
        training_resource_stability.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        layout5.addWidget(training_resource_stability)

        resource_stability_data = analyser.GetResourceStability(similar_ids)

        resource_sta_time = QLabel(f'Time: Avg-{resource_stability_data["training"]["time"]["avg"]:.3e} STD-{resource_stability_data["training"]["time"]["std"]:.3e}')
        layout5.addWidget(resource_sta_time)

        resource_sta_energy = QLabel(f'Energy: Avg-{resource_stability_data["training"]["energy"]["avg"]:.3e} STD-{resource_stability_data["training"]["energy"]["std"]:.3e}')
        layout5.addWidget(resource_sta_energy)

        resource_sta_temperature = QLabel(f'Temperature: Avg-{resource_stability_data["training"]["temperature"]["avg"]:.3e} STD-{resource_stability_data["training"]["temperature"]["std"]:.3e}')
        layout5.addWidget(resource_sta_temperature)

        resource_sta_memory = QLabel(f'Memory: Avg-{resource_stability_data["training"]["memory"]["avg"]:.3e} STD-{resource_stability_data["training"]["memory"]["std"]:.3e}')
        layout5.addWidget(resource_sta_memory)

        testing_resource_stability = QLabel('TESTING RESOURCE STABILITY')
        testing_resource_stability.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        layout5.addWidget(testing_resource_stability)
        
        resource_sta_time_tes = QLabel(f'Time: Avg-{resource_stability_data["testing"]["time"]["average"]["avg"]:.3e} STD-{resource_stability_data["testing"]["time"]["average"]["std"]:.3e}')
        layout5.addWidget(resource_sta_time_tes)
        
        resource_sta_energy_tes = QLabel(f'Energy: Avg-{resource_stability_data["testing"]["energy"]["average"]["avg"]:.3e} STD-{resource_stability_data["testing"]["energy"]["average"]["std"]:.3e}')
        layout5.addWidget(resource_sta_energy_tes)
        
        resource_sta_temperature_tes = QLabel(f'Temperature: Avg-{resource_stability_data["testing"]["temperature"]["average"]["avg"]:.3e} STD-{resource_stability_data["testing"]["temperature"]["average"]["std"]:.3e}')
        layout5.addWidget(resource_sta_temperature_tes)

        container6 = QFrame(self.entry_data)
        container6.setFrameStyle(QFrame.Box | QFrame.Plain)
        container6.setLineWidth(1)
        layout6 = QVBoxLayout(container6)
        layout.addWidget(container6)

        dissimilar_ids = analyser.ListApproximations(self.db.RetrieveProgram(data[2])[1], None, data[3], data[4])

        training_pareto = analyser.GetTrainingPareto(dissimilar_ids)
        for entry in training_pareto:
            entry['name'] = self.db.RetrieveApproxHistData(entry['index'])[1]

        testing_pareto = analyser.GetApproximationPareto(dissimilar_ids)
        for entry in testing_pareto:
            entry['name'] = self.db.RetrieveApproxHistData(entry['index'])[1]

        training_pareto_label = QLabel('TRAINING PARETO')
        training_pareto_label.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        layout6.addWidget(training_pareto_label)

        training_pareto_table = QTableWidget(container6)
        training_pareto_table.setRowCount(len(training_pareto))
        training_pareto_table.setColumnCount(5)
        training_pareto_table.setHorizontalHeaderLabels(['NAME', 'TIME', 'ENERGY', 'TEMPERATURE', 'MEMORY'])
        layout6.addWidget(training_pareto_table)

        for i in range(5):
            training_pareto_table.horizontalHeaderItem(i).setBackground(QColor('#C0C0C0'))

        for i in range(len(training_pareto)):
            training_pareto_table.setItem(i, 0, QTableWidgetItem(training_pareto[i]['name']))
            training_pareto_table.setItem(i, 1, QTableWidgetItem(str(training_pareto[i]['time'])))
            training_pareto_table.setItem(i, 2, QTableWidgetItem(str(training_pareto[i]['energy'])))
            training_pareto_table.setItem(i, 3, QTableWidgetItem(str(training_pareto[i]['temperature'])))
            training_pareto_table.setItem(i, 4, QTableWidgetItem(str(training_pareto[i]['memory'])))

        testing_pareto_label = QLabel('TESTING PARETO')
        testing_pareto_label.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        layout6.addWidget(testing_pareto_label)

        testing_pareto_label = QLabel('TESTING PARETO')
        testing_pareto_label.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        layout6.addWidget(testing_pareto_label)
        
        testing_pareto_table = QTableWidget(container6)
        testing_pareto_table.setRowCount(len(testing_pareto))
        testing_pareto_table.setColumnCount(4)
        testing_pareto_table.setHorizontalHeaderLabels(['NAME', 'TIME', 'ENERGY', 'TEMPERATURE'])
        layout6.addWidget(testing_pareto_table)
        
        for i in range(4):
            testing_pareto_table.horizontalHeaderItem(i).setBackground(QColor('#C0C0C0'))
        
        for i in range(len(testing_pareto)):
            testing_pareto_table.setItem(i, 0, QTableWidgetItem(testing_pareto[i]['name']))
            testing_pareto_table.setItem(i, 1, QTableWidgetItem(str(testing_pareto[i]['time'])))
            testing_pareto_table.setItem(i, 2, QTableWidgetItem(str(testing_pareto[i]['energy'])))
            testing_pareto_table.setItem(i, 3, QTableWidgetItem(str(testing_pareto[i]['temperature'])))
    def view_optimization(self, id):
        analyser = AutotuningAnalyser(self.db.name)
        
        data = self.db.RetrieveAutotuningHistData(id)
        dataframe = self.db.RetrieveAutotuningHist(id)
        
        layout = QHBoxLayout(self.entry_data)
        container1 = QFrame(self.entry_data)
        container1.setFrameStyle(QFrame.Box | QFrame.Plain)
        container1.setLineWidth(1)
        layout1 = QVBoxLayout(container1)
        layout.addWidget(container1)
        
        table = QLabel('AUTOTUNING')
        table.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        layout1.addWidget(table)
        
        ID = QLabel(f'ID : {id}')
        layout1.addWidget(ID)

        name = QLabel(f'Name: {data['name']}')
        layout1.addWidget(name)

        container2 = QFrame(self.entry_data)
        container2.setFrameStyle(QFrame.Box | QFrame.Plain)
        container2.setLineWidth(1)
        layout2 = QVBoxLayout(container2)
        layout.addWidget(container2)
        
        basic_metrics = QLabel('BASIC METRICS')
        basic_metrics.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        layout2.addWidget(basic_metrics)

        best_value = QLabel(f'Best Value: {analyser.BestValue(dataframe)}')
        layout2.addWidget(best_value)

        solution_found = QLabel(f'When Solution Was Found: {analyser.GetWhenSolutionWasFound(dataframe, analyser.BestValue(dataframe))}')
        layout2.addWidget(solution_found)

        area_under_curve = QLabel(f'Area Under Curve: {analyser.GetAreaUnderCurve(id, 0)}')
        layout2.addWidget(area_under_curve)

        execution_metrics = QLabel('EXECUTION METRICS')
        execution_metrics.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        layout2.addWidget(execution_metrics)

        exec_metrics = analyser.GetExecutionMetrics(dataframe)

        exec_time_total = QLabel(f'Time Total: {exec_metrics[0]["time_total"]}')
        layout2.addWidget(exec_time_total)

        exec_memory_avg = QLabel(f'Memory Average: {exec_metrics[0]["memory_avg"]}')
        layout2.addWidget(exec_memory_avg)

        exec_energy_total = QLabel(f'Energy Total: {exec_metrics[0]["energy_total"]}')
        layout2.addWidget(exec_energy_total)

        exec_temperature_avg = QLabel(f'Temperature Average: {exec_metrics[0]["temperature_avg"]}')
        layout2.addWidget(exec_temperature_avg)

        container3 = QFrame(self.entry_data)
        container3.setFrameStyle(QFrame.Box | QFrame.Plain)
        container3.setLineWidth(1)
        layout3 = QVBoxLayout(container3)
        layout.addWidget(container3)

        it_to_improvement = analyser.GetIterationsToImprovement(id)
        acc = 0
        aux = 0
        for i in range(len(it_to_improvement)):
            aux = it_to_improvement[i][1]
            it_to_improvement[i][1] = acc
            acc= acc + aux

        improvement_label = QLabel('Iterations to Improvement')
        improvement_label.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        layout3.addWidget(improvement_label)

        iterations_to_improvement_list = QTableWidget(container3)
        iterations_to_improvement_list.setRowCount(len(it_to_improvement))
        iterations_to_improvement_list.setColumnCount(2)
        iterations_to_improvement_list.setHorizontalHeaderLabels(['Best Value', 'Found'])
        for i in range(2):
            iterations_to_improvement_list.horizontalHeaderItem(i).setBackground(QColor('#C0C0C0'))
        for i in range(len(it_to_improvement)):
            iterations_to_improvement_list.setItem(i, 0, QTableWidgetItem(str(it_to_improvement[i][0])))
            iterations_to_improvement_list.setItem(i, 1, QTableWidgetItem(str(it_to_improvement[i][1])))
        layout3.addWidget(iterations_to_improvement_list)

        convergence_label = QLabel('Convergence Rate: ')
        convergence_label.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        layout3.addWidget(convergence_label)

        window = int(dataframe['data'].shape[0]/5)
        convergence_rate = analyser.GetConvergenceRate(id, window)
        
        convergence_list = QTableWidget(container3)
        convergence_list.setRowCount(len(convergence_rate))
        convergence_list.setColumnCount(2)
        convergence_list.setHorizontalHeaderLabels(['Window', 'Rate'])
        for i in range(2):
            convergence_list.horizontalHeaderItem(i).setBackground(QColor('#C0C0C0'))
        for i in range(len(convergence_rate)):
            convergence_list.setItem(i, 0, QTableWidgetItem(f'{i*window+1}-{(i+1)*window}'))
            convergence_list.setItem(i, 1, QTableWidgetItem(str(convergence_rate[i])))
        layout3.addWidget(convergence_list)

        diversities = analyser.GetSolutionDiversity(id, window)

        diversity_label = QLabel('Solution Diversity')
        diversity_label.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        layout3.addWidget(diversity_label)

        diversity_list = QTableWidget(container3)
        diversity_list.setRowCount(len(diversities))
        diversity_list.setColumnCount(4)
        diversity_list.setHorizontalHeaderLabels(['Window', 'Input', 'Input dimensions', 'Output'])
        for i in range(4):
            diversity_list.horizontalHeaderItem(i).setBackground(QColor('#C0C0C0'))
        for i in range(len(diversities)):
            diversity_list.setItem(i, 0, QTableWidgetItem(f'{i*window+1}-{(i+1)*window}'))
            diversity_list.setItem(i, 1, QTableWidgetItem(str(diversities[i]['in_avg'])))
            diversity_list.setItem(i, 2, QTableWidgetItem(str(diversities[i]['in_dim_avg'])))
            diversity_list.setItem(i, 3, QTableWidgetItem(str(diversities[i]['out_avg'])))   
        layout3.addWidget(diversity_list)

        container4 = QFrame(self.entry_data)
        container4.setFrameStyle(QFrame.Box | QFrame.Plain)
        container4.setLineWidth(1)
        layout4 = QVBoxLayout(container4)
        layout.addWidget(container4)

        dissimilar_ids = analyser.ListOptimizations(program=dataframe['program'], machine=dataframe['machine'])

        comparison_label = QLabel('Comparison of techniques')
        comparison_label.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        layout4.addWidget(comparison_label)

        comparison = analyser.CompareOptimizations(dissimilar_ids)
        for i in reversed(range(len(comparison['history']))):
            comparison['history'][i][2] = comparison['history'][i-1][2]
        comparison['history'][i][2] = 0

        comparison_list = QTableWidget(container4)
        comparison_list.setRowCount(len(comparison['history']))
        comparison_list.setColumnCount(3)
        comparison_list.setHorizontalHeaderLabels(['Technique', 'Best Value', 'Found'])
        for i in range(3):
            comparison_list.horizontalHeaderItem(i).setBackground(QColor('#C0C0C0'))
        for i in range(len(comparison['history'])):
            comparison_list.setItem(i, 0, QTableWidgetItem(str(self.db.RetrieveAutotuningHistData(dissimilar_ids[comparison['history'][i][0]])['autotuning'])))
            comparison_list.setItem(i, 1, QTableWidgetItem(str(comparison['history'][i][1])))
            comparison_list.setItem(i, 2, QTableWidgetItem(str(comparison['history'][i][2])))
        layout4.addWidget(comparison_list)

        pareto_label = QLabel('Pareto Set')
        pareto_label.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        layout4.addWidget(pareto_label)

        pareto_set = analyser.GetParetoSet(dissimilar_ids, {'value': 'smaller', 'time_avg': 'smaller', 'memory_avg': 'smaller', 'energy_avg': 'smaller', 'temperature_avg': 'smaller'}, [dataframe['data'].shape[0]-1])

        pareto_list = QTableWidget(container4)
        pareto_list.setRowCount(len(pareto_set[dataframe['data'].shape[0]-1]))
        pareto_list.setColumnCount(6)
        pareto_list.setHorizontalHeaderLabels(['Technique', 'Best Value', 'Time', 'Memory', 'Energy', 'Temperature'])
        for i in range(6):
            pareto_list.horizontalHeaderItem(i).setBackground(QColor('#C0C0C0'))
        for i in range(len(pareto_set[dataframe['data'].shape[0]-1])):
            pareto_list.setItem(i, 0, QTableWidgetItem(str(self.db.RetrieveAutotuningHistData(pareto_set[dataframe['data'].shape[0]-1][i][0])['autotuning'])))
            pareto_list.setItem(i, 1, QTableWidgetItem(str(pareto_set[dataframe['data'].shape[0]-1][i][1][0])))
            pareto_list.setItem(i, 2, QTableWidgetItem(str(pareto_set[dataframe['data'].shape[0]-1][i][1][1])))
            pareto_list.setItem(i, 3, QTableWidgetItem(str(pareto_set[dataframe['data'].shape[0]-1][i][1][2])))
            pareto_list.setItem(i, 4, QTableWidgetItem(str(pareto_set[dataframe['data'].shape[0]-1][i][1][3])))
            pareto_list.setItem(i, 5, QTableWidgetItem(str(pareto_set[dataframe['data'].shape[0]-1][i][1][4])))
        layout4.addWidget(pareto_list)


#####


    def help(self):
        self.connected_window_help = QWidget()
        self.floating_layout_help = QHBoxLayout(self.connected_window_help)

        toolbar = QToolBar(self.connected_window_help)
        toolbar.setOrientation(Qt.Orientation.Vertical)
        self.floating_layout_help.addWidget(toolbar, stretch=1)

        database_creation = toolbar.addAction('Database')
        database_creation.triggered.connect(self.help_database)
        toolbar.addSeparator()
        data_viewing = toolbar.addAction('Data Viewing')
        data_viewing.triggered.connect(self.help_data_viewing)
        toolbar.addSeparator()
        data_deletion = toolbar.addAction('Data Creation and Deletion')
        data_deletion.triggered.connect(self.help_data_deletion)
        toolbar.addSeparator()
        program_execution = toolbar.addAction('Program Execution')
        program_execution.triggered.connect(self.help_program_execution)
        toolbar.addSeparator()
        autotuning_techniques = toolbar.addAction('Autotuning Techniques')
        autotuning_techniques.triggered.connect(self.help_autotuning_techniques)
        toolbar.addSeparator()
        approximation_techniques = toolbar.addAction('Approximation Techniques')
        approximation_techniques.triggered.connect(self.help_approximation_techniques)
        toolbar.addSeparator()
        sampling_algorithms = toolbar.addAction('Sampling Algorithms')
        sampling_algorithms.triggered.connect(self.help_sampling_algorithms)
        toolbar.addSeparator()
        self.right_container_help = QFrame(self.connected_window_help)
        self.right_layout_help = QVBoxLayout(self.right_container_help)
        self.floating_layout_help.addWidget(self.right_container_help, stretch=10)

        self.connected_window_help.setWindowTitle('Help')
        self.connected_window_help.setFixedSize(800, 450)
        self.connected_window_help.show()

#MLP, CNN, RNN, LSTM, GRU, DT, RF, GB, GP, SGD, KNN, SVR
#Redes Neurais Artificiais: Multi-Layer Perceptron (MLP), Redes Neurais Convolucionais (CNN), Redes Neurais Recorrentes (RNN), Long-Short Term Memory (LSTM) e Gated Recurrent Unit (GRU)
#Árvores de Decisão (DT): Florestas Aleatórias (RF) e Gradient Boosting (GB)
#Misc: Processos Gaussianos (GP), Gradiente Descendente Estocástico (SGD), K-Nearest Neighbours (KNN), e Support Vector Regression (SVR)

    def _clear_help_content(self):
        while self.right_layout_help.count():
            item = self.right_layout_help.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def help_database(self):
        self._clear_help_content()

        basic_info = QFrame(self.right_container_help)
        basic_info.setFrameStyle(QFrame.Box | QFrame.Plain)
        basic_info.setLineWidth(1)
        basic_layout = QVBoxLayout(basic_info)
        self.right_layout_help.addWidget(basic_info)

        basic_info_title = QLabel('BASIC DATABASE INFORMATION')
        basic_info_title.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        basic_info_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        basic_info_title.setFont(QFont('sans-serif', 15))
        basic_layout.addWidget(basic_info_title)

        basic_info_label_1 = QLabel('Default Database Information')
        basic_info_label_1.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        basic_layout.addWidget(basic_info_label_1)

        basic_info_1 = QLabel('On opening the application, the default database is opened or created if it does not exist.')
        basic_info_1.setWordWrap(True)
        basic_info_1.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_1)

        basic_info_2 = QLabel('The default database contains 7 Autotuning Techniques, 12 Approximation Techniques and 2 Sampling Algorithms. Additionally, these programs are included on newly created databases.')
        basic_info_2.setWordWrap(True)
        basic_info_2.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_2)

        basic_info_label_2 = QLabel('Database Composition')
        basic_info_label_2.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        basic_layout.addWidget(basic_info_label_2)

        basic_info_3 = QLabel('Databases are comprised of two elements, a sqlite relational database and a folder that contains python and parquet files.\nThe separate files are used to store programs, such as approximation techniques and programs for optimization, and large datasets stored in .parquet files, such as training datasets and optimization histories.\nThe relational database stores smaller data, such as computer hardware information and the path to related files.')
        basic_info_3.setWordWrap(True)
        basic_info_3.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_3)

        basic_info_label_3 = QLabel('Database Access')
        basic_info_label_3.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        basic_layout.addWidget(basic_info_label_3)

        basic_info_4 = QLabel('On opening the application, the default database is opened or created if it does not exist.\nTo access a different database, open the Open>Search tab and select it\'s sqlite file.\nDatabases must be located within the \'database\' folder.\nTo export a database, click the Export button and navigate the destination folder where the database\'s zip file will be created.')
        basic_info_4.setWordWrap(True)
        basic_info_4.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_4)

        basic_layout.addItem(QSpacerItem(0, 0, hData=QSizePolicy.Minimum, vData=QSizePolicy.Expanding))
    def help_data_viewing(self):
        self._clear_help_content()

        basic_info = QFrame(self.right_container_help)
        basic_info.setFrameStyle(QFrame.Box | QFrame.Plain)
        basic_info.setLineWidth(1)
        basic_layout = QVBoxLayout(basic_info)
        self.right_layout_help.addWidget(basic_info)

        basic_info_title = QLabel('DATA VIEWING INFORMATION')
        basic_info_title.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        basic_info_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        basic_info_title.setFont(QFont('sans-serif', 15))
        basic_layout.addWidget(basic_info_title)

        basic_info_label_1 = QLabel('Selecting view of table')
        basic_info_label_1.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        basic_layout.addWidget(basic_info_label_1)

        basic_info_1 = QLabel('To change which database table is being currently viewed, click \'View\' and select the derised table.\nThe selected table will appear on the column to the left of the application.')
        basic_info_1.setWordWrap(True)
        basic_info_1.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_1)

        basic_info_label_2 = QLabel('Selecting entry for detailed information')
        basic_info_label_2.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        basic_layout.addWidget(basic_info_label_2)
        
        basic_info_2 = QLabel('Double clicking an entry of the selected table will display detailed information on the lower container and relational information about the entry on the right.')
        basic_info_2.setWordWrap(True)
        basic_info_2.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_2)

        basic_info_label_3 = QLabel('Detailed informations')
        basic_info_label_3.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        basic_layout.addWidget(basic_info_label_3)
                
        basic_info_3 = QLabel('Programs: Display of the program\'s code for review and edit.')
        basic_info_3.setWordWrap(True)
        basic_info_3.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_3)

        basic_info_4 = QLabel('Machines: Operating System Name, Operating System Release, Operating System Version, Processor Architecture, Processor Instruction Set, Number of CPU Cores, Available Random Access Memory and Network Interface Cards Speeds')
        basic_info_4.setWordWrap(True)
        basic_info_4.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_4)
        
        basic_info_5 = QLabel('Dataset Generators: Display of the program\'s code for review and edit.')
        basic_info_5.setWordWrap(True)
        basic_info_5.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_5)

        basic_info_6 = QLabel('Datasets: Number of entries, Dimensions of entries and preview of the dataset')
        basic_info_6.setWordWrap(True)
        basic_info_6.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_6)

        basic_info_7 = QLabel('Approximation Techniques: Display of the program\'s code for review and edit.')
        basic_info_7.setWordWrap(True)
        basic_info_7.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_7)

        basic_info_8 = QLabel('Approximations: Root mean square error, Greatest absolute error, Covariance, Pearson correlation, Training resources, Testing resources, Approximation stability, Stability of resources on training, Stability of resources on testing, Pareto set of approximation training and Pareto set of approximation testing')
        basic_info_8.setWordWrap(True)
        basic_info_8.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_8)

        basic_info_9 = QLabel('Autotuning Techniques: Display of the program\'s code for review and edit.')
        basic_info_9.setWordWrap(True)
        basic_info_9.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_9)

        basic_info_10 = QLabel('Optimizations: Best value found, When the best solution was found, Area under curve, Total time spent, Average memory required, Total energy spent, Average temperature, Best solutions found during optimization, Convergence rate during optimization, Diversity of inputs and outputs during optimization, Comparison of performance and resource usage of different techniques and Pareto set of optimization performance and resources')
        basic_info_10.setWordWrap(True)
        basic_info_10.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_10)

        basic_layout.addItem(QSpacerItem(0, 0, hData=QSizePolicy.Minimum, vData=QSizePolicy.Expanding))
    def help_data_deletion(self):
        self._clear_help_content()
        
        basic_info = QFrame(self.right_container_help)
        basic_info.setFrameStyle(QFrame.Box | QFrame.Plain)
        basic_info.setLineWidth(1)
        basic_layout = QVBoxLayout(basic_info)
        self.right_layout_help.addWidget(basic_info)
        
        basic_info_title = QLabel('DATA CREATION AND DELETION INFORMATION')
        basic_info_title.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        basic_info_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        basic_info_title.setFont(QFont('sans-serif', 15))
        basic_layout.addWidget(basic_info_title)

        basic_info_label_1 = QLabel('General information')
        basic_info_label_1.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        basic_layout.addWidget(basic_info_label_1)

        basic_info_1 = QLabel('Programs, Autotuning Techniques, Approximation Techniques and Dataset Generators names in .python files must match their names in the database.')
        basic_info_1.setWordWrap(True)
        basic_info_1.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_1)

        basic_info_2 = QLabel('To remove data use the \'Remove\' tool to avoid discrepancies between the relational database and related files.')
        basic_info_2.setWordWrap(True)
        basic_info_2.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_2)

        basic_info_label_2 = QLabel('Deleting data')
        basic_info_label_2.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        basic_layout.addWidget(basic_info_label_2)

        basic_info_3 = QLabel('To delete an entry of the database, select \'Remove\', select the data\' respective table and enter it\'s name')
        basic_info_3.setWordWrap(True)
        basic_info_3.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_3)

        basic_info_label_3 = QLabel('Data creation')
        basic_info_label_3.setStyleSheet("""border: 1px solid rgb(0, 0, 0); background-color: #C0C0C0;""")
        basic_layout.addWidget(basic_info_label_3)

        basic_info_4 = QLabel('Programs: Select Add>Program and enter the number of inputs. Afterwards, insert the program through detailed view or editing the file directly')
        basic_info_4.setWordWrap(True)
        basic_info_4.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_4)

        basic_info_5 = QLabel('Machines: Select Add>Machine and enter the name of the current machine')
        basic_info_5.setWordWrap(True)
        basic_info_5.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_5)

        basic_info_6 = QLabel('Dataset Generators: Select Add>Dataset Generator and enter the generator\'s name. Afterwards, insert the program through detailed view or editing the file directly')
        basic_info_6.setWordWrap(True)
        basic_info_6.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_6)

        basic_info_7 = QLabel('Datasets: Select Execute>Dataset Generator, insert Dataset Generator, Program and Machine to be used. Additionally insert the name of the dataset and number of entries')
        basic_info_7.setWordWrap(True)
        basic_info_7.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_7)

        basic_info_8 = QLabel('Approximation Techniques: Select Add>Approximation Technique and enter the generator\'s name. Afterwards, insert the program through detailed view or editing the file directly')
        basic_info_8.setWordWrap(True)
        basic_info_8.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_8)

        basic_info_9 = QLabel('Approximations: Select Execute>Approximation Technique, insert Program, Approximation Technique, Training Dataset and Testing Dataset. Additionally insert the name of the approximation')
        basic_info_9.setWordWrap(True)
        basic_info_9.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_9)

        basic_info_10 = QLabel('Autotuning Techniques: Select Add>Autotuning Technique and enter the generator\'s name. Afterwards, insert the program through detailed view or editing the file directly')
        basic_info_10.setWordWrap(True)
        basic_info_10.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_10)

        basic_info_11 = QLabel('Optimizations: Select Execute>Autotuning Technique, insert Program, Machine, Autotuning Technique, *Approximation Technique and *Training Dataset. Additionally insert the name of the optimization. *Approximation Technique and Training Dataset are not required')
        basic_info_11.setWordWrap(True)
        basic_info_11.setFont(QFont('sans-serif', 10))
        basic_layout.addWidget(basic_info_11)

        basic_layout.addItem(QSpacerItem(0, 0, hData=QSizePolicy.Minimum, vData=QSizePolicy.Expanding))
    def help_program_execution(self):
        print('data viewing help')
    def help_autotuning_techniques(self):
        print('autotuning techniques help')
    def help_approximation_techniques(self):
        print('approximation techniques help')
    def help_sampling_algorithms(self):
        print('samling algorithms help')

app = QApplication()

window = application()

app.exec()