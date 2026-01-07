from game import BOARD_WIDTH, BOARD_HEIGHT, DEFAULT_SEED, INTERVAL, BLOCK_LIMIT, Board, RandomAdversary
from player import SelectedPlayer
import math
import time
import multiprocessing
import operator
from random import seed
import numpy as np
import copy
import random

class Candidate:
    def __init__(self, candidateDict):
        self.Holes = candidateDict['Holes']
        self.AggrHeight = candidateDict['AggrHeight']
        self.CompletedLines = candidateDict['CompletedLines']
        self.Bumpiness = candidateDict['Bumpiness']
        self.Tetris = candidateDict['Tetris']
        self.RightMost = candidateDict['RightMost']
        self.Gaps = candidateDict['Gaps']
        self.after8AggrHeight = candidateDict['after8AggrHeight']
        self.after8MaxCol = candidateDict['after8MaxCol']
        self.after8CompletedLines = candidateDict['after8CompletedLines']
        self.after8Bumpiness = candidateDict['after8Bumpiness']
        self.after8Gaps = candidateDict['after8Gaps']
        self.Fitness = None

    def mutateElement(self, value, mutationrate):
        if np.random.random(1)[0] < mutationrate:
            return percentageDelta(value)
        return value

    def mutate(self):
        mutRate = 0.12
        self.Holes = self.mutateElement(self.Holes, mutRate)
        self.AggrHeight = self.mutateElement(self.AggrHeight, mutRate)
        self.CompletedLines = self.mutateElement(self.CompletedLines, mutRate)
        self.Bumpiness = self.mutateElement(self.Bumpiness, mutRate)
        self.Tetris = self.mutateElement(self.Tetris, mutRate)
        self.RightMost = self.mutateElement(self.RightMost, mutRate)
        self.Gaps = self.mutateElement(self.Gaps, mutRate)
        self.after8AggrHeight = self.mutateElement(self.after8AggrHeight, mutRate)
        self.after8MaxCol = self.mutateElement(self.after8MaxCol, mutRate)
        self.after8CompletedLines = self.mutateElement(self.after8CompletedLines, mutRate)
        self.after8Bumpiness = self.mutateElement(self.after8Bumpiness, mutRate)
        self.after8Gaps = self.mutateElement(self.after8Gaps, mutRate)

    def addFitness(self, fitnessScore):
        self.Fitness = fitnessScore

    def clone(self):
        return copy.deepcopy(self)

    def __repr__(self):
        return 'Candidate( Holes: ' + str(self.Holes) + ' AggrHeight: ' + str(self.AggrHeight) + ' CompletedLines: ' + str(self.CompletedLines) + ' Bumpiness: ' + str(self.Bumpiness) + ' Tetris: ' + str(self.Tetris) + ' RightMost: ' + str(self.RightMost)+' Gaps: ' + str(self.Gaps)+' after8AggrHeight: '+str(self.after8AggrHeight)+' after8MaxCol: '+str(self.after8MaxCol)+' after8CompletedLines: '+str(self.after8CompletedLines)+' after8Bumpiness: '+str(self.after8Bumpiness)+' after8Gaps: '+str(self.after8Gaps)+' )'

class Population:
    def __init__(self):
        self.candidates = []
        self.rounds = 10
        self.latestTotalFitness = 0
        self.currentCandidate = None

    def addCandidate(self, candidate):
        self.candidates.append(candidate)

    def computeFitnesses(self):
        totFitness = 0
        seeds = [8, 100, 22, 122, 612, 222, 127, 329, 431, 174]
        for cand in self.candidates:
            totScore = 0
            self.currentCandidate = cand
            p = multiprocessing.Pool(6) # Adjusted pool size for safety
            results = p.map(self.computeSProc, seeds)
            p.close(); p.join()
            for seed_val, score in results:
                totScore += score
            cand.Fitness = totScore
            totFitness += totScore
        self.sortByFitness()
        self.latestTotalFitness = totFitness

    def computeSProc(self, seed):
        board = Board(BOARD_WIDTH, BOARD_HEIGHT)
        adversary = RandomAdversary(seed, BLOCK_LIMIT)
        player = SelectedPlayer(self.currentCandidate)
        try:
            for move in board.run(player, adversary):
                i = board.score
        except: pass
        finally:
            score = board.score
            print(seed, score) # REMOVED PRINTING
        return (seed, score)

    def sortByFitness(self):
        self.candidates = sorted(self.candidates, key=operator.attrgetter("Fitness"), reverse=True)

    def naturalSelection(self):
        newCandidates = []
        self.sortByFitness()
        parent = self.candidates[0]
        child = parent.clone()
        newCandidates.append(child)
        mutatedchild = child.clone()
        mutatedchild.mutate()
        newCandidates.append(mutatedchild)
        while len(newCandidates) < len(self.candidates):
            randomParent = self.selectCandidate()
            child = randomParent.clone()
            child.mutate()
            newCandidates.append(child)
        self.candidates = newCandidates

    def selectCandidate(self):
        rand = np.random.random(1)[0]*self.latestTotalFitness
        sum = 0
        for cand in self.candidates:
            sum += cand.Fitness
            if sum > rand: return cand
        return None

    def getLength(self): return len(self.candidates)

def percentageDelta(value):
    variance = value * 0.2
    return value + np.random.random(1)[0]*2*variance - variance

def generateRandomCandidate():
    # TRULY RANDOM INITIALIZATION
    randomCandidate = {
        'Holes': random.uniform(-10, 10),
        'AggrHeight': random.uniform(-10, 10),
        'CompletedLines': random.uniform(-10, 10),
        'Bumpiness': random.uniform(-10, 10),
        'Tetris': random.uniform(-100, 100),
        'RightMost': random.uniform(-10, 10),
        'Gaps': random.uniform(-10, 10),
        'after8AggrHeight': random.uniform(-10, 10),
        'after8MaxCol': random.uniform(-10, 10),
        'after8CompletedLines': random.uniform(-10, 10),
        'after8Bumpiness': random.uniform(-10, 10),
        'after8Gaps': random.uniform(-10, 10)
    }
    return randomCandidate

def startLearning():
    popSize = 6  #POPULATION SIZE
    pop = Population()
    c = Candidate(generateRandomCandidate())
    pop.addCandidate(c)
    for i in range(popSize-1):
        c = Candidate(generateRandomCandidate())
        c.mutate()
        pop.addCandidate(c)
    generation = 0
    print('Calculating fitness for gen=0 (random) population')
    pop.computeFitnesses()
    pop.sortByFitness()
    print('Average Fitness: ', pop.latestTotalFitness//pop.getLength())
    print('Highest Fitness: ', pop.candidates[0].Fitness)
    print('Fittest candidate values: ', pop.candidates[0])
    while True:
        pop.naturalSelection()
        generation += 1
        print('Checking fitness of new candidates, gen=', generation)
        pop.computeFitnesses()
        pop.sortByFitness()
        print('Highest Fitness: ', pop.candidates[0].Fitness)
        print('Fittest candidate values: ', pop.candidates[0])

if __name__ == '__main__':
    startLearning()