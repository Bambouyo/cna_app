<?php
/**
 * Template : page détail d'une formation (programme + inscription).
 *
 * Variable disponible : $formation_id.
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

$user_id       = get_current_user_id();
$instructeur_id = get_post_meta( $formation_id, '_sntpt_instructeur', true );
$niveau        = get_post_meta( $formation_id, '_sntpt_niveau', true );
$duree         = get_post_meta( $formation_id, '_sntpt_duree_estimee', true );
$objectifs     = get_post_meta( $formation_id, '_sntpt_objectifs', true );
$prerequis     = get_post_meta( $formation_id, '_sntpt_prerequis', true );
$lecons        = SNTPT_Helpers::get_lecons_formation( $formation_id );

$inscription   = $user_id ? SNTPT_Helpers::est_inscrit( $user_id, $formation_id ) : null;
$pourcentage   = $user_id ? SNTPT_Helpers::pourcentage_progression( $user_id, $formation_id ) : 0;
$est_complete  = $user_id ? SNTPT_Helpers::formation_completee( $user_id, $formation_id ) : false;
?>
<div class="sntpt-formation-detail" data-formation-id="<?php echo esc_attr( $formation_id ); ?>">

	<div class="sntpt-formation-detail__meta">
		<?php if ( $niveau ) : ?><span class="sntpt-badge sntpt-badge--niveau"><?php echo esc_html( ucfirst( $niveau ) ); ?></span><?php endif; ?>
		<?php if ( $duree ) : ?><span>⏱ <?php echo esc_html( $duree ); ?></span><?php endif; ?>
		<span>📚 <?php echo esc_html( count( $lecons ) ); ?> <?php esc_html_e( 'leçons', 'sntpt-formation' ); ?></span>
		<?php if ( $instructeur_id ) : ?>
			<span><?php esc_html_e( 'Formateur :', 'sntpt-formation' ); ?> <?php echo esc_html( get_the_author_meta( 'display_name', $instructeur_id ) ); ?></span>
		<?php endif; ?>
	</div>

	<div class="sntpt-formation-detail__inscription">
		<?php if ( ! is_user_logged_in() ) : ?>
			<p><?php esc_html_e( 'Connectez-vous avec votre compte adhérent pour vous inscrire à cette formation.', 'sntpt-formation' ); ?></p>
			<a class="sntpt-btn sntpt-btn--principal" href="<?php echo esc_url( wp_login_url( get_permalink( $formation_id ) ) ); ?>"><?php esc_html_e( 'Se connecter', 'sntpt-formation' ); ?></a>
		<?php elseif ( ! SNTPT_Adherent::is_adherent_actif( $user_id ) ) : ?>
			<p class="sntpt-alerte"><?php esc_html_e( 'Votre cotisation syndicale doit être à jour pour accéder aux formations. Contactez votre section syndicale.', 'sntpt-formation' ); ?></p>
		<?php elseif ( $inscription ) : ?>
			<div class="sntpt-barre-progression">
				<div class="sntpt-barre-progression__remplissage" style="width: <?php echo esc_attr( $pourcentage ); ?>%;"></div>
			</div>
			<p><?php echo esc_html( $pourcentage ); ?>% <?php esc_html_e( 'complété', 'sntpt-formation' ); ?></p>
			<?php if ( $est_complete ) : ?>
				<a class="sntpt-btn sntpt-btn--principal" href="<?php echo esc_url( add_query_arg( 'sntpt_action', 'certificat', get_permalink( $formation_id ) ) ); ?>">🎓 <?php esc_html_e( 'Voir mon certificat', 'sntpt-formation' ); ?></a>
				<?php echo do_shortcode( '[sntpt_certificat id="' . $formation_id . '"]' ); ?>
			<?php elseif ( ! empty( $lecons ) ) : ?>
				<a class="sntpt-btn sntpt-btn--principal" href="<?php echo esc_url( get_permalink( $lecons[0]->ID ) ); ?>"><?php esc_html_e( 'Continuer la formation', 'sntpt-formation' ); ?></a>
			<?php endif; ?>
		<?php else : ?>
			<button class="sntpt-btn sntpt-btn--principal sntpt-btn-inscription" data-formation-id="<?php echo esc_attr( $formation_id ); ?>">
				<?php esc_html_e( "S'inscrire à cette formation", 'sntpt-formation' ); ?>
			</button>
			<p class="sntpt-inscription-message" aria-live="polite"></p>
		<?php endif; ?>
	</div>

	<?php if ( $objectifs ) : ?>
		<div class="sntpt-formation-detail__objectifs">
			<h3><?php esc_html_e( 'Ce que vous allez apprendre', 'sntpt-formation' ); ?></h3>
			<ul>
				<?php foreach ( array_filter( array_map( 'trim', explode( "\n", $objectifs ) ) ) as $ligne ) : ?>
					<li>✔ <?php echo esc_html( $ligne ); ?></li>
				<?php endforeach; ?>
			</ul>
		</div>
	<?php endif; ?>

	<?php if ( $prerequis ) : ?>
		<div class="sntpt-formation-detail__prerequis">
			<h3><?php esc_html_e( 'Prérequis', 'sntpt-formation' ); ?></h3>
			<p><?php echo esc_html( $prerequis ); ?></p>
		</div>
	<?php endif; ?>

	<div class="sntpt-formation-detail__programme">
		<h3><?php esc_html_e( 'Programme de la formation', 'sntpt-formation' ); ?></h3>
		<?php if ( empty( $lecons ) ) : ?>
			<p><?php esc_html_e( 'Le programme sera bientôt disponible.', 'sntpt-formation' ); ?></p>
		<?php else : ?>
			<ol class="sntpt-liste-lecons">
				<?php foreach ( $lecons as $i => $lecon ) :
					$type    = get_post_meta( $lecon->ID, '_sntpt_type', true );
					$duree_l = get_post_meta( $lecon->ID, '_sntpt_duree', true );
					$gratuit = get_post_meta( $lecon->ID, '_sntpt_gratuit', true );
					$terminee = $user_id ? SNTPT_Helpers::lecon_terminee( $user_id, $lecon->ID ) : false;
					$accessible = $gratuit || $inscription;
					$icone = 'video' === $type ? '🎬' : ( 'quiz' === $type ? '📝' : '📄' );
					?>
					<li class="sntpt-liste-lecons__item <?php echo $terminee ? 'sntpt-liste-lecons__item--termine' : ''; ?>">
						<?php if ( $accessible ) : ?>
							<a href="<?php echo esc_url( get_permalink( $lecon->ID ) ); ?>">
								<?php echo esc_html( $icone ); ?> <?php echo esc_html( get_the_title( $lecon ) ); ?>
								<?php if ( $terminee ) : ?><span class="sntpt-check">✓</span><?php endif; ?>
							</a>
						<?php else : ?>
							<span class="sntpt-liste-lecons__verrou">🔒 <?php echo esc_html( get_the_title( $lecon ) ); ?></span>
						<?php endif; ?>
						<?php if ( $duree_l ) : ?><span class="sntpt-liste-lecons__duree"><?php echo esc_html( $duree_l ); ?></span><?php endif; ?>
						<?php if ( $gratuit ) : ?><span class="sntpt-badge sntpt-badge--gratuit"><?php esc_html_e( 'Aperçu', 'sntpt-formation' ); ?></span><?php endif; ?>
					</li>
				<?php endforeach; ?>
			</ol>
		<?php endif; ?>
	</div>
</div>
