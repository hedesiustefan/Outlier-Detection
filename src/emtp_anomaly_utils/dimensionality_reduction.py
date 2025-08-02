from sklearn.decomposition import PCA
import pandas as pd
from sklearn.manifold import TSNE


def reduce_data_pca(data: pd.DataFrame, n_components: int = 2) -> pd.DataFrame:
    pca = PCA(n_components)
    reduced_data = pca.fit_transform(data)
    reduced_df = pd.DataFrame(
        reduced_data,
        index=data.index,
        columns=[f"PC{i+1}" for i in range(n_components)],
    )
    return reduced_df


def reduce_data_tsne(data: pd.DataFrame, n_components: int = 2) -> pd.DataFrame:
    tsne = TSNE(n_components=n_components, random_state=42)
    reduced_data = tsne.fit_transform(data)
    reduced_df = pd.DataFrame(
        reduced_data,
        index=data.index,
        columns=[f"TSNE{i+1}" for i in range(n_components)],
    )
    return reduced_df
