from torch import nn


class GRUNet(nn.Module):
    def __init__(self, n_inputs, hidden, dropout):
        super().__init__()
        self.gru = nn.GRU(n_inputs, hidden, batch_first=True)
        self.head = nn.Sequential(nn.Dropout(dropout), nn.Linear(hidden, 1))

    def forward(self, x):
        return self.head(self.gru(x)[0][:, -1]).squeeze(-1)
