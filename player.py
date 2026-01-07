from random import Random
from game import Direction, Rotation, Action, Shape

holeCoeff = 2.823967005932788
heightCoeff = 9.587592364076698
onetothreeCoeff = -5.429163648391279
bumpsCoeff = -7.365834241663163
tetrisCoeff = 32.278161313571815
rightMostCoeff = -1.7031380019077176
gapsCoeff = -7.763100638377042

after8AggrHeight = -9.250809155059072
after8MaxColCoeff = 5.960262078979206
after8OnetothreeCoeff = 1.0669372820482508
after8BumpsCoeff = -1.2234623845656891
after8GapsCoeff = 5.090483704932209

lastScore = 0
lastHoles = 0
discards = 0

class AIPlayer:
    def __init__(self, candidate=None, seed=None):
        self.random = Random(seed)
        global holeCoeff, heightCoeff, onetothreeCoeff, bumpsCoeff, tetrisCoeff, rightMostCoeff, gapsCoeff, after8MaxColCoeff, after8OnetothreeCoeff, after8BumpsCoeff, after8GapsCoeff, after8AggrHeight
        
        if candidate is not None:
            holeCoeff = candidate.Holes
            heightCoeff = candidate.AggrHeight
            onetothreeCoeff = candidate.CompletedLines
            bumpsCoeff = candidate.Bumpiness
            tetrisCoeff = candidate.Tetris
            rightMostCoeff = candidate.RightMost
            gapsCoeff = candidate.Gaps
            after8AggrHeight = candidate.after8AggrHeight
            after8MaxColCoeff = candidate.after8MaxCol
            after8OnetothreeCoeff = candidate.after8CompletedLines
            after8BumpsCoeff = candidate.after8Bumpiness
            after8GapsCoeff = candidate.after8Gaps

    def choose_action(self, board):
        global lastHoles, lastScore, discards
        lastHoles = countHoles(board)
        lastScore = board.score
        bestMove = chooseBestMove(board)
        newHoles = countHoles(bestMove[2])
        if (newHoles > 0 and discards < 10):
            discards += 1
            return Action.Discard
        return bestMove[0]

# --- HEURISTICS ---
def countHoles(sandbox):
    holes = 0
    for y in range(sandbox.height):
        for x in range(sandbox.width):
            if (x, y) not in sandbox.cells:
                for upperYs in range(0, y):
                    if (x, upperYs) in sandbox.cells:
                        holes += 1
                        break
    return holes

def calcHeight(sandbox):
    highness = 0
    for x in range(sandbox.width):
        highness += columnHeight(sandbox, x)
    return highness ** 2

def columnHeight(sandbox, x):
    height = 0
    for y in range(0, sandbox.height):
        if (x, y) in sandbox.cells:
            height += (sandbox.height-y)
            break
    return height

def roadBump(sandbox):
    bumpy = 0
    diff = 0
    for x in range(sandbox.width-2):
        diff = abs(columnHeight(sandbox, x)-columnHeight(sandbox, x+1))
        bumpy += diff
    if diff > 3:
        bumpy *= 2
    return bumpy

def Tetris(sandbox, complines):
    if complines >= 4: return 1
    return 0

def realCompletedLines(sandbox):
    global lastScore
    diffScore = sandbox.score - lastScore
    if diffScore >= 1600: return 4
    elif diffScore >= 400: return 3
    elif diffScore >= 100: return 2
    elif diffScore >= 42: return 1
    else: return 0

def completedLines(sandbox, complines):
    if complines < 4: return complines
    return 0

def freeRightMostLine(sandbox):
    if columnHeight(sandbox, 9) != 0: return 1
    return 0

def maxLineHeight(sandbox):
    maxHeight = 0
    for x in range(sandbox.width):
        hx = columnHeight(sandbox, x)
        if hx > maxHeight: maxHeight = hx
    return maxHeight

def bigGaps(sandbox):
    gaps = 0
    for column in range(1, sandbox.width):
        chLeft = columnHeight(sandbox, column-1)
        chCurrentColumn = columnHeight(sandbox, column)
        deltaH = chCurrentColumn - chLeft
        if deltaH > 0: gaps += deltaH
    return gaps ** 2

def evalBoard(sandbox):
    global holeCoeff, heightCoeff, onetothreeCoeff, bumpsCoeff, tetrisCoeff, rightMostCoeff, gapsCoeff, after8MaxColCoeff, after8OnetothreeCoeff, after8BumpsCoeff, after8GapsCoeff, after8AggrHeight
    holes = countHoles(sandbox)
    height = calcHeight(sandbox)
    completedline = realCompletedLines(sandbox)
    onetothreelines = completedLines(sandbox, completedline)
    bumps = roadBump(sandbox)
    tetris = Tetris(sandbox, completedline)
    righMostLine = freeRightMostLine(sandbox)
    maximumColumnHeight = maxLineHeight(sandbox)
    gaps = bigGaps(sandbox)

    if maximumColumnHeight > 13 or holes > 0:
        return holeCoeff*holes + after8OnetothreeCoeff * onetothreelines + after8BumpsCoeff*bumps + tetrisCoeff*tetris + after8AggrHeight*height+rightMostCoeff * righMostLine + after8MaxColCoeff*maximumColumnHeight + after8GapsCoeff*gaps

    return holeCoeff*holes + heightCoeff * height + onetothreeCoeff * onetothreelines + bumpsCoeff*bumps + tetrisCoeff*tetris + rightMostCoeff * righMostLine + gapsCoeff*gaps

def moveHorizontally(sandbox, previousMoves, direction, shifts):
    moves = previousMoves.copy()
    newSandbox = sandbox.clone()
    ret = None
    for shift in range(0, shifts+1):
        ret = newSandbox.move(direction)
        moves.append(direction)
        if ret: break
    if not ret:
        newSandbox.move(Direction.Drop)
        moves.append(Direction.Drop)
    return newSandbox, moves

def findHorizontalMoves(sandbox, previousMoves):
    bestAction = []
    bestScore = -1000000
    bestSandbox = None
    if sandbox.falling is not None:
        leftmoves = distanceFrom0X(sandbox)
        rightmoves = 10-findPieceWidth(sandbox) - leftmoves
        for move in range(0, leftmoves):
            movedSandbox, moves = moveHorizontally(sandbox, previousMoves, Direction.Left, move)
            newSandboxScore = 0
            if sandbox.next is not None:
                newBoard = movedSandbox.clone()
                newSandboxScore += chooseBestMove(newBoard)[1]
            newSandboxScore += evalBoard(movedSandbox)
            if (newSandboxScore > bestScore):
                bestAction = moves.copy(); bestScore = newSandboxScore; bestSandbox = movedSandbox
        for move in range(0, rightmoves):
            movedSandbox, moves = moveHorizontally(sandbox, previousMoves, Direction.Right, move)
            newSandboxScore = 0
            if sandbox.next is not None:
                newBoard = movedSandbox.clone()
                newSandboxScore += chooseBestMove(newBoard)[1]
            newSandboxScore += evalBoard(movedSandbox)
            if (newSandboxScore > bestScore):
                bestAction = moves.copy(); bestScore = newSandboxScore; bestSandbox = movedSandbox
        moves = previousMoves.copy()
        movedSandbox = sandbox.clone()
        newSandboxScore = 0
        if movedSandbox.falling:
            movedSandbox.move(Direction.Drop)
            moves.append(Direction.Drop)
        if sandbox.next is not None:
            newBoard = movedSandbox.clone()
            newSandboxScore += chooseBestMove(newBoard)[1]
        newSandboxScore += evalBoard(movedSandbox)
        if (newSandboxScore > bestScore):
            bestAction = moves.copy(); bestScore = newSandboxScore; bestSandbox = movedSandbox
    return bestScore, bestAction, bestSandbox

def distanceFrom0X(sandbox):
    min_x = 100
    for pair in sandbox.falling.cells:
        if (pair[0] < min_x): min_x = pair[0]
    return min_x

def findPieceWidth(sandbox):
    min_x = 100; max_x = -1
    for pair in sandbox.falling.cells:
        if (pair[0] > max_x): max_x = pair[0]
        if (pair[0] < min_x): min_x = pair[0]
    return (max_x-min_x+1)

def chooseBestMove(sandbox_original):
    bestScore = -1000000; bestAction = []; bestSandbox = None
    if sandbox_original.falling is not None:
        rots = 4
        if sandbox_original.falling.shape == Shape.O: rots = 1
        if sandbox_original.falling.shape == Shape.I: rots = 2
        for rotation in range(0, rots):
            sandbox = sandbox_original.clone()
            if sandbox.falling is not None:
                actions = []
                if rotation == 1:
                    try: sandbox.rotate(Rotation.Clockwise)
                    except: pass
                    actions.append(Rotation.Clockwise)
                if rotation == 2:
                    try: sandbox.rotate(Rotation.Clockwise); sandbox.rotate(Rotation.Clockwise)
                    except: pass
                    actions.append(Rotation.Clockwise); actions.append(Rotation.Clockwise)
                if rotation == 3:
                    try: sandbox.rotate(Rotation.Anticlockwise)
                    except: pass
                    actions.append(Rotation.Anticlockwise)
            score, totalActions, sandbox = findHorizontalMoves(sandbox, actions)
            if score > bestScore:
                bestAction = totalActions.copy(); bestScore = score; bestSandbox = sandbox
    return bestAction, bestScore, bestSandbox

SelectedPlayer = AIPlayer