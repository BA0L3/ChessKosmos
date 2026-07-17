import numpy as np
from collections import defaultdict

class MonteCarloTreeSearchNode:
    def __init__(self, state, team, parent=None, parent_action=None, IQ=100, n_teams=2):
        """
        state: trạng thái game
        team: team ID của BOT này (1..n_teams)
        parent: node cha
        parent_action: nước đi từ cha -> node này
        IQ: số simulations
        n_teams: tổng số người chơi (2 hoặc 4)
        """
        self.IQ = min(max(IQ, 0), 1000)
        self.state = state
        self.team = team
        self.n_teams = n_teams

        self.parent = parent
        self.parent_action = parent_action
        self.children = []

        self._number_of_visits = 0
        self._results = defaultdict(int)

        # Khởi tạo kết quả cho tất cả team
        for t in range(1, n_teams+1):
            self._results[t] = 0

        self._untried_actions = self.untried_actions()

    def untried_actions(self):
        return self.state.get_legal_actions()

    def winable(self):
        """
        Điểm W của node từ góc nhìn team BOT.
        Ở bản đơn giản: thắng = +1, thua = -1.
        """
        wins = self._results[self.team]
        loses = sum(v for t, v in self._results.items() if t != self.team)
        return wins - loses

    def n_of_visited(self):
        return self._number_of_visits

    def expand(self):
        action = self._untried_actions.pop()
        next_state = self.state.move(action)
        child_node = MonteCarloTreeSearchNode(
            next_state,
            team=self.team,
            parent=self,
            parent_action=action,
            IQ=self.IQ,
            n_teams=self.n_teams
        )
        self.children.append(child_node)
        return child_node

    def is_terminal_node(self):
        return self.state.is_game_over()

    def rollout(self):
        current_rollout_state = self.state
        while not current_rollout_state.is_game_over():
            possible_moves = current_rollout_state.get_legal_actions()
            action = self.rollout_policy(possible_moves)
            current_rollout_state = current_rollout_state.move(action)
        return current_rollout_state.game_result()  # trả về team thắng

    def backpropagate(self, result):
        """
        result: team thắng (1..n_teams) hoặc 0 nếu hòa
        """
        self._number_of_visits += 1
        if result != 0:
            self._results[result] += 1
        if self.parent:
            self.parent.backpropagate(result)

    def is_fully_expanded(self):
        return len(self._untried_actions) == 0

    def best_child(self, c_param=0.1):
        choices_weights = [
            (c.winable() / (c.n_of_visited() + 1e-6)) +
            c_param * np.sqrt((2 * np.log(self.n_of_visited() + 1)) / (c.n_of_visited() + 1e-6))
            for c in self.children
        ]
        return self.children[np.argmax(choices_weights)]

    @staticmethod
    def heuristic_score(state, team):
        if state.is_game_over():
            result = state.game_result()
            if result == team:
                return 1000
            elif result != 0:
                return -1000
            else:
                return 0
        return state.evaluate(team)  # bạn tự viết evaluate(team) trong class State

    def rollout_policy(self, possible_moves):
        scores = []
        for action in possible_moves:
            next_state = self.state.move(action)
            score = MonteCarloTreeSearchNode.heuristic_score(next_state, self.state.player_turn)
            scores.append(score)

        exp_scores = np.exp(np.array(scores) / 10.0)  # "nhiệt độ"
        probs = exp_scores / np.sum(exp_scores)
        return np.random.choice(possible_moves, p=probs)

    def _tree_policy(self):
        current_node = self
        while not current_node.is_terminal_node():
            if not current_node.is_fully_expanded():
                return current_node.expand()
            else:
                current_node = current_node.best_child()
        return current_node

    def best_action(self):
        for _ in range(self.IQ):
            v = self._tree_policy()
            reward = v.rollout()
            v.backpropagate(reward)

        visits = np.array([c.n_of_visited() for c in self.children])
        probs = visits / visits.sum()
        return np.random.choice(self.children, p=probs).parent_action
