import sys
import csv
import json


def parse_input(input_csv):
    """Reads the CSV and initializes problem variables."""
    with open(input_csv, 'r') as f:
        reader = csv.DictReader(f)
        row = next(reader)
        print(row)
    
        N = int(row['N'])
        D = int(row['D'])
        N_s = int(row['N_s'])
        N_g = int(row['N_g'])
        m = int(row['m'])
        a = int(row['a'])
        e = int(row['e'])
        T = float(row['T'])
        days = row['days'].strip()
        max_shifts = int(row['K'])
        leaves = row['leaves'].strip()
    return N, D, N_s, N_g, m, a, e, T, days, max_shifts, leaves



def build_csp(max_nurses, max_days, Ns, Ng, m, a, e, day_types, max_shifts, leave_days):

    return {
        'N': max_nurses,
        'D': max_days,
        'N_s': Ns,
        'N_g': Ng,
        'M': m,
        'A': a,
        'E': e,
        'dayType': day_types,
        'max_shifts': max_shifts,
        'nurseLeaves': [leave_days[i * max_days:(i + 1) * max_days] for i in range(max_nurses)],
        'roster': [[None] * max_days for _ in range(max_nurses)],
        'prev_shift': [None] * max_nurses,
        'streak': [0] * max_nurses,
        'total_shifts': [0] * max_nurses,
        'start_time': None,
    }


def is_surgical(i, N_s):
    return i < N_s


def generate_domain(i,d, csp):

    if csp['nurseLeaves'][i][d] == 'L':
        return ['R']
    
    base = ['M', 'A', 'E', 'R']
    if is_surgical(i, csp['N_s']) and csp['dayType'][d] == 'S':
        base.append('B')
    return base


def order_values(options, m, a, e, csp):
    required_m = csp['M'] - m
    required_a = csp['A'] - a
    required_e = csp['E'] - e



    def score(shift):
        if shift == 'B': return -2 * (int(required_m > 0) + int(required_a > 0))
        if shift == 'M': return -2 if required_m > 0 else 1
        if shift == 'A': return -2 if required_a > 0 else 1
        if shift == 'E': return -2 if required_e > 0 else 1
        if shift == 'R': return 2
        return 0

    return sorted(options, key=score)

def build_result(csp):
    result = {}

    for i in range(csp['N']):
        for d in range(csp['D']):
            result[f"N{i}_{d}"] = csp['roster'][i][d]
    return result


def is_consistent(value, i, assignment, csp):
    present_m, present_a, present_e = assignment['present_m'], assignment['present_a'], assignment['present_e']


    if value in ('M', 'B') and present_m + 1 > csp['M']: return False
    if value in ('A', 'B') and present_a + 1 > csp['A']: return False
    if value == 'E' and present_e + 1 > csp['E']: return False

    prev = csp['prev_shift'][i]

    
    if prev in ('M', 'B') and value in ('M', 'B'): return False
    if prev == 'E' and value in ('M', 'B'): return False
    if prev == 'B' and value not in ('R', 'E'): return False
    if value != 'R' and csp['streak'][i] >= 5: return False



    if value == 'B':
        add=2
    else:
        if value == 'R':
            add = 0
        else:
            add = 1
    if csp['total_shifts'][i] + add > csp['max_shifts']: return False

    return True


def select_unassigned_variable(assignment, csp):


    best_nurse = None
    best_values = None
    min_len = float('inf')
    day = assignment['day']

    for i in assignment['remaining']:
        valid_values = []
        for val in generate_domain(i, day, csp):
            if is_consistent(val, i, assignment, csp):
                valid_values.append(val)

        if len(valid_values) < min_len:
            best_nurse = i
            best_values = valid_values
            min_len = len(valid_values)
            if min_len == 0:
                break


    assignment['select_value'] = best_values
    return best_nurse


def order_domain_value(i, assignment, csp):

    values = assignment.get('select_value')


    if values is None:
        values = generate_domain(i, assignment['day'], csp)
    return order_values(values, assignment['present_m'], assignment['present_a'], assignment['present_e'], csp)


def INFERENCE(csp, assignment):

    day = assignment['day']
    remaining = assignment['remaining']
    present_m = assignment['present_m']
    present_a = assignment['present_a']
    present_e = assignment['present_e']


    required_m = csp['M'] - present_m
    required_a = csp['A'] - present_a
    required_e = csp['E'] - present_e

    if required_m < 0 or required_a < 0 or required_e < 0:
        return 'failure'
    

    if csp['dayType'][day] == 'S':
        min_required = required_e + max(required_m, required_a)
    else:
        min_required = required_e + required_m + required_a

    if len(remaining) < min_required:
        return 'failure'



    possible_m = possible_a = possible_e = 0
    possible_b = 0
    for i in remaining:
        values = generate_domain(i, day, csp)
        if any(is_consistent(v, i, assignment, csp) for v in values if v in ('M','B')):
            possible_m += 1
        if any(is_consistent(v, i, assignment, csp) for v in values if v in ('A','B')):
            possible_a += 1
        if 'E' in values and is_consistent('E', i, assignment, csp):
            possible_e += 1
        if 'B' in values and is_consistent('B', i, assignment, csp):
            possible_b += 1


    if possible_m < required_m or possible_a < required_a or possible_e < required_e:
        return 'failure'



    if csp['dayType'][day] == 'S' and possible_b == 0:
        if not any(csp['roster'][i][day] == 'B' for i in range(csp['N_s'])):
            return 'failure'

    return 'success'




def backtrack(assignment, csp):

    day = assignment['day']
    remaining = assignment['remaining']
    present_m, present_a, present_e = assignment['present_m'], assignment['present_a'], assignment['present_e']

    if day == csp['D']:
        return assignment 
    

    if not remaining:
        if present_m == csp['M'] and present_a == csp['A'] and present_e == csp['E']:
            if csp['dayType'][day] == 'S':
                surgical_nurse_working = False
                for i in range(csp['N_s']):
                    if csp['roster'][i][day] == 'B':
                        surgical_nurse_working = True

                if not surgical_nurse_working: return 'failure'
            
            next_day_assignment = {
                'day': day + 1, 'remaining': list(range(csp['N'])), 
                'present_m': 0, 'present_a': 0, 'present_e': 0
            }
            return backtrack(next_day_assignment, csp)
        return 'failure'


    u_nurse = select_unassigned_variable(assignment, csp)
    if u_nurse is None: 
        return 'failure'
    

    for value in order_domain_value(u_nurse, assignment, csp):
            csp['roster'][u_nurse][day] = value
            old_prev = csp['prev_shift'][u_nurse]
            old_streak = csp['streak'][u_nurse]
            old_total = csp['total_shifts'][u_nurse]
            
            csp['prev_shift'][u_nurse] = value
            csp['streak'][u_nurse] = 0 if value == 'R' else csp['streak'][u_nurse] + 1
            if value == 'B':
                csp['total_shifts'][u_nurse] += 2
            else:
                if value == 'R':
                     csp['total_shifts'][u_nurse] += 0
                else:
                     csp['total_shifts'][u_nurse] += 1

            new_m = present_m + (1 if value in ('M', 'B') else 0)
            new_a = present_a + (1 if value in ('A', 'B') else 0)
            new_e = present_e + (1 if value == 'E' else 0)

            new_remaining = remaining.copy()
            new_remaining.remove(u_nurse)
            
            new_assignment = {
                'day': day, 'remaining': new_remaining, 
                'present_m': new_m, 'present_a': new_a, 'present_e': new_e
            }

            inferences = INFERENCE(csp, new_assignment)
            
            if inferences != 'failure':
                result = backtrack(new_assignment, csp)
                if result != 'failure':
                    return result

            csp['prev_shift'][u_nurse] = old_prev
            csp['streak'][u_nurse] = old_streak
            csp['total_shifts'][u_nurse] = old_total
            csp['roster'][u_nurse][day] = None

    return 'failure'


def backtracking_search(csp):
    initial_assignment = {
        'day': 0, 'remaining': list(range(csp['N'])),
        'present_m': 0, 'present_a': 0, 'present_e': 0
    }


    result = backtrack(initial_assignment, csp)
    return result != 'failure'


def get_solution(max_nurses, max_days, Ns, Ng, m, a, e, day_types, max_shifts, leave_days):

    csp = build_csp(max_nurses, max_days, Ns, Ng, m, a, e, day_types, max_shifts, leave_days)


    if backtracking_search(csp):
        return build_result(csp)
    return {}


if __name__ == '__main__':
    sys.setrecursionlimit(10000)
    N, D, Ns, Ng, m, a, e, T, days, max_shifts, leaves = parse_input(sys.argv[1])
    output_file = sys.argv[2]

    solution = get_solution(N, D, Ns, Ng, m, a, e,days, max_shifts, leaves)
    with open(output_file, 'w') as f:
        json.dump(solution, f)