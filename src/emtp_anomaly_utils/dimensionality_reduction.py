import pandas as pd
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE


def reduce_data_pca(data: pd.DataFrame, n_components: int = 2) -> pd.DataFrame:
    """
    Reduce the dimensionality of the input DataFrame using PCA.

    Args:
        data (pd.DataFrame): Input data to reduce.
        n_components (int): Number of principal components to keep. Defaults to 2.

    Returns:
        pd.DataFrame: DataFrame with reduced dimensions.
    """
    pca = PCA(n_components)
    reduced_data = pca.fit_transform(data)
    reduced_df = pd.DataFrame(
        reduced_data,
        index=data.index,
        columns=[f"PC{i+1}" for i in range(n_components)],
    )
    return reduced_df


def reduce_data_tsne(data: pd.DataFrame, n_components: int = 2) -> pd.DataFrame:
    """
    Reduce the dimensionality of the input DataFrame using t-SNE.

    Args:
        data (pd.DataFrame): Input data to reduce.
        n_components (int): Number of t-SNE components to keep. Defaults to 2.

    Returns:
        pd.DataFrame: DataFrame with reduced dimensions.
    """
    tsne = TSNE(n_components=n_components, random_state=42)
    reduced_data = tsne.fit_transform(data)
    reduced_df = pd.DataFrame(
        reduced_data,
        index=data.index,
        columns=[f"TSNE{i+1}" for i in range(n_components)],
    )
    return reduced_df
