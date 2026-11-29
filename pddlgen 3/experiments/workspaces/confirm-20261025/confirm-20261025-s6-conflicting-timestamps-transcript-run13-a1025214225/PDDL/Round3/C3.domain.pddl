(define (domain crane-blocksworld-c3)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table)
  (:predicates
    (clear ?b - block)
    (flagged ?t - table)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (marked ?b - block)
    (on ?b1 - block ?b2 - block)
    (ontable ?b - block ?t - table)
    (sealed ?b - block)
    (table-full ?t - table)
    (holding ?c - crane ?b - block)
  )

  (:action pickup-standard
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (not (marked ?b)) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action pickup-heavy-capable
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (heavy-capable ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (not (marked ?b)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action unstack-standard
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (marked ?b1)) (not (heavy ?b1)))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (not (clear ?b1)) (not (on ?b1 ?b2)) (clear ?b2))
  )

  (:action unstack-heavy-capable
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (heavy-capable ?c) (clear ?b1) (on ?b1 ?b2) (not (marked ?b1)))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (not (clear ?b1)) (not (on ?b1 ?b2)) (clear ?b2))
  )

  (:action putdown
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (clear ?b) (ontable ?b ?t) (table-full ?t))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (marked ?b2)) (not (sealed ?b1)))
    :effect (and (handempty ?c) (not (holding ?c ?b1)) (clear ?b1) (not (clear ?b2)) (on ?b1 ?b2))
  )
)
