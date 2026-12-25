import sys
import csv
import json
import random

random.seed(42)
def parse_input(input_csv):
    """Reads the CSV and initializes problem variables."""
    with open(input_csv, 'r') as f:
        reader = csv.DictReader(f)
        row = next(reader)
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


def build_csp(max_nurses, max_days, Ns, Ng, m, a, e, day_types, max_shifts, leave_days, T):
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
        'shift_counts': {i: {'M': 0, 'A': 0, 'E': 0} for i in range(max_nurses)},
        'T': T,
        'best_roster': None,
        'best_cost': float('inf')
    }


def is_surgical(i, N_s):
    return i < N_s


def build_domain(i, d, csp):
    if csp['nurseLeaves'][i][d] == 'L':
        return ['R']
    base = ['M', 'A', 'E', 'R']
    if is_surgical(i, csp['N_s']) and csp['dayType'][d] == 'S':
        base.append('B')
    return base


def order_values(values, m, a, e, u_nurse, csp):
    required_m = csp['M'] - m
    required_a = csp['A'] - a
    required_e = csp['E'] - e
    counts = csp['shift_counts'][u_nurse]

    def score(shift):
        if shift == 'B': base = -10 * (int(required_m > 0) + int(required_a > 0))
        elif shift == 'M': base = -10 if required_m > 0 else 5
        elif shift == 'A': base = -10 if required_a > 0 else 5
        elif shift == 'E': base = -10 if required_e > 0 else 5
        elif shift == 'R': base = 10
        else: base = 0
        
        soft_score = 0
        if shift in ('M', 'B'): soft_score += counts['M']
        if shift in ('A', 'B'): soft_score += counts['A']
        if shift == 'E': soft_score += counts['E']
        
        return base + soft_score

    return sorted(values, key=score)


def cal_roster_cost(roster, csp):
    total_cost = 0
    for i in range(csp['N']):
        c_m = sum(1 for d in range(csp['D']) if roster[i][d] in ('M', 'B'))
        c_a = sum(1 for d in range(csp['D']) if roster[i][d] in ('A', 'B'))
        c_e = sum(1 for d in range(csp['D']) if roster[i][d] == 'E')
        nurse_cost = 3 * (c_m**2 + c_a**2 + c_e**2) - (c_m + c_a + c_e)**2
        total_cost += nurse_cost
    return total_cost


def check_consistency(value, i, assignment, csp):
    present_m, present_a, present_e = assignment['present_m'], assignment['present_a'], assignment['present_e']

    if value in ('M', 'B') and present_m + 1 > csp['M']: return False
    if value in ('A', 'B') and present_a + 1 > csp['A']: return False
    if value == 'E' and present_e + 1 > csp['E']: return False

    prev = csp['prev_shift'][i]
    if prev in ('M', 'B') and value in ('M', 'B'): return False
    if prev == 'E' and value in ('M', 'B'): return False
    if prev == 'B' and value not in ('R', 'E'): return False
    if value != 'R' and csp['streak'][i] >= 5: return False

    add = 2 if value == 'B' else (0 if value == 'R' else 1)
    if csp['total_shifts'][i] + add > csp['max_shifts']: return False

    return True


def select_unassigned_variable(assignment, csp):
    best_nurse = None
    best_values = None
    min_len = float('inf')
    day = assignment['day']

    for i in assignment['remaining']:
        valid_values = []
        for val in build_domain(i, day, csp):
            if check_consistency(val, i, assignment, csp):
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
        values = build_domain(i, assignment['day'], csp)
    return order_values(values, assignment['present_m'], assignment['present_a'], assignment['present_e'], i, csp)


def inference(csp, assignment):
    day = assignment['day']
    remaining = assignment['remaining']
    present_m = assignment['present_m']
    present_a = assignment['present_a']
    present_e = assignment['present_e']

    required_m = csp['M'] - present_m
    required_a = csp['A'] - present_a
    required_e = csp['E'] - present_e

    if required_m < 0 or required_a < 0 or required_e < 0: return 'failure'
    min_required = required_e + (max(required_m, required_a) if csp['dayType'][day] == 'S' else (required_m + required_a))
    if len(remaining) < min_required: return 'failure'

    possible_m = possible_a = possible_e = possible_b = 0
    for i in remaining:
        values = build_domain(i, day, csp)
        if any(check_consistency(v, i, assignment, csp) for v in values if v in ('M','B')): possible_m += 1
        if any(check_consistency(v, i, assignment, csp) for v in values if v in ('A','B')): possible_a += 1
        if 'E' in values and check_consistency('E', i, assignment, csp): possible_e += 1
        if 'B' in values and check_consistency('B', i, assignment, csp): possible_b += 1

    if possible_m < required_m or possible_a < required_a or possible_e < required_e: return 'failure'
    if csp['dayType'][day] == 'S' and possible_b == 0:
        if not any(csp['roster'][i][day] == 'B' for i in range(csp['N_s'])):
            return 'failure'

    return 'success'


def backtrack(assignment, csp):
    if csp['best_roster'] is not None:
        return 'success'

    day = assignment['day']
    remaining = assignment['remaining']
    present_m, present_a, present_e = assignment['present_m'], assignment['present_a'], assignment['present_e']

    if day == csp['D']:
        csp['best_roster'] = [row[:] for row in csp['roster']]
        csp['best_cost'] = cal_roster_cost(csp['best_roster'], csp)
        return 'success' 

    if not remaining:
        if present_m == csp['M'] and present_a == csp['A'] and present_e == csp['E']:
            if csp['dayType'][day] == 'S':
                if not any(csp['roster'][i][day] == 'B' for i in range(csp['N_s'])): return 'failure'
            
            next_day_assignment = {
                'day': day + 1, 'remaining': list(range(csp['N'])), 
                'present_m': 0, 'present_a': 0, 'present_e': 0
            }
            return backtrack(next_day_assignment, csp)
        return 'failure'

    u_nurse = select_unassigned_variable(assignment, csp)
    if u_nurse is None: return 'failure'

    for value in order_domain_value(u_nurse, assignment, csp):
        csp['roster'][u_nurse][day] = value
        old_prev = csp['prev_shift'][u_nurse]
        old_streak = csp['streak'][u_nurse]
        old_total = csp['total_shifts'][u_nurse]
        
        csp['prev_shift'][u_nurse] = value
        csp['streak'][u_nurse] = 0 if value == 'R' else csp['streak'][u_nurse] + 1
        if value == 'B': csp['total_shifts'][u_nurse] += 2
        elif value != 'R': csp['total_shifts'][u_nurse] += 1
        
        if value in ('M', 'B'): csp['shift_counts'][u_nurse]['M'] += 1
        if value in ('A', 'B'): csp['shift_counts'][u_nurse]['A'] += 1
        if value == 'E': csp['shift_counts'][u_nurse]['E'] += 1

        new_m = present_m + (1 if value in ('M', 'B') else 0)
        new_a = present_a + (1 if value in ('A', 'B') else 0)
        new_e = present_e + (1 if value == 'E' else 0)

        new_remaining = remaining.copy()
        new_remaining.remove(u_nurse)
        
        new_assignment = {
            'day': day, 'remaining': new_remaining, 
            'present_m': new_m, 'present_a': new_a, 'present_e': new_e
        }

        if inference(csp, new_assignment) != 'failure':
            result = backtrack(new_assignment, csp)
            if result == 'success':
                return result

        if value in ('M', 'B'): csp['shift_counts'][u_nurse]['M'] -= 1
        if value in ('A', 'B'): csp['shift_counts'][u_nurse]['A'] -= 1
        if value == 'E': csp['shift_counts'][u_nurse]['E'] -= 1
        csp['prev_shift'][u_nurse] = old_prev
        csp['streak'][u_nurse] = old_streak
        csp['total_shifts'][u_nurse] = old_total
        csp['roster'][u_nurse][day] = None

    return 'failure'


def check_nurse_validity(roster, nurse_idx, csp):
    total_shifts = 0
    streak = 0
    
    for d in range(csp['D']):
        val = roster[nurse_idx][d]
        
        if csp['nurseLeaves'][nurse_idx][d] == 'L' and val != 'R': return False
        
        if val == 'B':
            if not is_surgical(nurse_idx, csp['N_s']) or csp['dayType'][d] != 'S': return False
            
        add = 2 if val == 'B' else (0 if val == 'R' else 1)
        total_shifts += add
        if total_shifts > csp['max_shifts']: return False
        
        if val != 'R':
            if streak >= 5: return False
            streak += 1
        else:
            streak = 0
            
        if d > 0:
            prev = roster[nurse_idx][d-1]
            if prev in ('M', 'B') and val in ('M', 'B'): return False
            if prev == 'E' and val in ('M', 'B'): return False
            if prev == 'B' and val not in ('R', 'E'): return False
            
    return True


def local_search(csp):
    if not csp['best_roster']: return
    
    current_roster = [row[:] for row in csp['best_roster']]
    current_cost = csp['best_cost']
    
    best_roster = [row[:] for row in current_roster]
    best_cost = current_cost
    
    max_iterations = int(csp['T'] * 5000)
    if max_iterations < 20000: max_iterations = 20000 
    
    for _ in range(max_iterations):
        d = random.randint(0, csp['D'] - 1)
        n1 = random.randint(0, csp['N'] - 1)
        n2 = random.randint(0, csp['N'] - 1)
        
        if n1 == n2 or current_roster[n1][d] == current_roster[n2][d]:
            continue
            
        current_roster[n1][d], current_roster[n2][d] = current_roster[n2][d], current_roster[n1][d]
        
        if check_nurse_validity(current_roster, n1, csp) and check_nurse_validity(current_roster, n2, csp):
            new_cost = cal_roster_cost(current_roster, csp)
            diff = current_cost - new_cost
            
            if diff >= 0:
                current_cost = new_cost
                if new_cost < best_cost:
                    best_cost = new_cost
                    best_roster = [row[:] for row in current_roster]
            else:
                if random.random() < 0.02: 
                    current_cost = new_cost
                else:
                    # Reject the bad move and revert
                    current_roster[n1][d], current_roster[n2][d] = current_roster[n2][d], current_roster[n1][d]
        else:
            # Invalid move, revert
            current_roster[n1][d], current_roster[n2][d] = current_roster[n2][d], current_roster[n1][d]
            
    csp['best_roster'] = best_roster
    csp['best_cost'] = best_cost


def get_solution(max_nurses, max_days, Ns, Ng, m, a, e, day_types, max_shifts, leave_days, T):
    csp = build_csp(max_nurses, max_days, Ns, Ng, m, a, e, day_types, max_shifts, leave_days, T)
    
    initial_assignment = {
        'day': 0, 'remaining': list(range(csp['N'])),
        'present_m': 0, 'present_a': 0, 'present_e': 0
    }
    backtrack(initial_assignment, csp)
    
    if csp['best_roster']:
        local_search(csp)
        
    if not csp['best_roster']:
        return {}
        
    result = {}
    for i in range(csp['N']):
        for d in range(csp['D']):
            result[f"N{i}_{d}"] = csp['best_roster'][i][d]
    return result


if __name__ == '__main__':
    sys.setrecursionlimit(10000)
    N, D, Ns, Ng, m, a, e, T, days, max_shifts, leaves = parse_input(sys.argv[1])
    output_file = sys.argv[2]

    solution = get_solution(N, D, Ns, Ng, m, a, e, days, max_shifts, leaves, T)
    with open(output_file, 'w') as f:
        json.dump(solution, f)