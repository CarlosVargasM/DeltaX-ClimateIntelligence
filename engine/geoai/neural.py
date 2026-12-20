"""PyTorch U-Net and temporal CNN candidates; input is a numeric matrix only."""
import numpy as np
import torch
from torch import nn


def block(a,b):
    return nn.Sequential(nn.Conv2d(a,b,3,padding=1),nn.ReLU(),nn.Conv2d(b,b,3,padding=1),nn.ReLU())


class UNet(nn.Module):
    def __init__(self, channels):
        super().__init__()
        self.e1=block(channels,8); self.e2=block(8,16); self.mid=block(16,32)
        self.pool=nn.MaxPool2d(2); self.up2=nn.ConvTranspose2d(32,16,2,2); self.d2=block(32,16)
        self.up1=nn.ConvTranspose2d(16,8,2,2); self.d1=block(16,8); self.out=nn.Conv2d(8,1,1)

    def forward(self,x):
        a=self.e1(x); b=self.e2(self.pool(a)); c=self.mid(self.pool(b))
        d=self.d2(torch.cat((self.up2(c),b),dim=1)); e=self.d1(torch.cat((self.up1(d),a),dim=1))
        return self.out(e).squeeze(1)


class TemporalCNN(nn.Module):
    def __init__(self,channels):
        super().__init__()
        self.net=nn.Sequential(nn.Conv1d(channels,16,3,padding=1),nn.ReLU(),nn.Conv1d(16,32,3,padding=1),nn.ReLU(),nn.AdaptiveAvgPool1d(1),nn.Flatten(),nn.Linear(32,1))

    def forward(self,x):
        return self.net(x).squeeze(1)


def fit_predict(model,x,y,test,*,epochs,seed):
    if type(epochs) is not int or epochs < 1 or epochs > 1000:
        raise ValueError('Invalid epoch count')
    torch.manual_seed(seed); torch.set_num_threads(1)
    axes=(0,*range(2,x.ndim)); mean=x.mean(axis=axes,keepdims=True); sd=x.std(axis=axes,keepdims=True)
    sd=np.where(sd>1e-8,sd,1.0)
    train=torch.as_tensor((x-mean)/sd,dtype=torch.float32); truth=torch.as_tensor(y,dtype=torch.float32)
    xt=torch.as_tensor((test-mean)/sd,dtype=torch.float32)
    network=(UNet if model=='unet' else TemporalCNN)(x.shape[1]); opt=torch.optim.Adam(network.parameters(),lr=.003)
    loader=torch.utils.data.DataLoader(torch.utils.data.TensorDataset(train,truth),batch_size=8,shuffle=True,generator=torch.Generator().manual_seed(seed))
    loss=nn.BCEWithLogitsLoss(); network.train()
    for _ in range(epochs):
        for a,b in loader:
            opt.zero_grad(); l=loss(network(a),b); l.backward(); opt.step()
    network.eval()
    with torch.no_grad():
        return (network(xt)>=0).to(torch.int32).numpy()
