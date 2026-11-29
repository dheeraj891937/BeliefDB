(define (domain crane-blocksworld-c4)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table)
  (:predicates
    (clear ?x - block)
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

  (:action pickup-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (ontable ?b ?t) (clear ?b) (not (flagged ?t))
                       (or (not (heavy ?b)) (heavy-capable ?c)))
    :effect (and (not (handempty ?c)) (not (ontable ?b ?t)) (not (clear ?b))
                 (not (table-full ?t)) (holding ?c ?b))
  )

  (:action putdown-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (ontable ?b ?t) (clear ?b))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (marked ?b2)) (not (sealed ?b1)))
    :effect (and (not (holding ?c ?b1)) (not (clear ?b2)) (handempty ?c)
                 (on ?b1 ?b2) (clear ?b1))
  )

  (:action unstack
    :parameters (?c - crane ?b1 - block ?b2 - block ?t - table)
    :precondition (and (handempty ?c) (on ?b1 ?b2) (clear ?b1)
                       (or (not (heavy ?b1)) (heavy-capable ?c))
                       (not (and (ontable ?b2 ?t) (flagged ?t))))
    :effect (and (not (handempty ?c)) (not (on ?b1 ?b2)) (not (clear ?b1))
                 (holding ?c ?b1) (clear ?b2))
  )
)
