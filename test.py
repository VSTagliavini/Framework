from function_loader import LoadFunctions
from dataset_manager import DatasetManager, LoadSampler
from approximation_recorder import ApproximatorRecorder, LoadApproximator
from autotuning_recorder import OptimizationRecorder, LoadOptimizer

a = LoadFunctions('programs/test_program.py')
print(a)
testfunction = a['testfunction']
print(testfunction([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]))

LHS = LoadSampler('sampling_techniques/LHS.py', 'LHS')
dataset_generator = DatasetManager(LHS, 'Laptop', testfunction, 8, database='test')
training_dataset = dataset_generator.GenerateDataset('train_lhs', 500)
testing_dataset = dataset_generator.GenerateDataset('test_lhs', 250)

DT = LoadApproximator('approximation_techniques/test_DT.py', 'DT')
approximator = DT()
approximator.SetName('DT')

app_recorder = ApproximatorRecorder(testfunction, 8, measure_approximation_history=True, measure_flops=True, measure_time=True, measure_memory=True, measure_energy=True, measure_temperature=True, database='test')
app_recorder.SetApproximationAlgorithm(approximator)

app_recorder.Train(training_dataset)
app_recorder.Test('test1', testing_dataset)

optimizer = LoadOptimizer('autotuning_techniques/GeneticAlgorithm.py', 'GA')
ga = optimizer(50, 30, 0.25, 0.125, 'roulette_exclusive', 'two_points')
ga.SetName('GeneticAlgorithm')

opt_recorder = OptimizationRecorder('Laptop', testfunction, 8, measure_optimizing_history=True, measure_time=True, measure_memory=True, measure_energy=True, measure_temperature=True, database='test')
opt_recorder.SetAutotuningAlgorithm(ga)

opt_recorder.Optimize(['opt1', 'opt2', 'opt3', 'opt4', 'opt5'], 250, 'executions', 5)